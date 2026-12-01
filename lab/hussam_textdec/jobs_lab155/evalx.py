"""Decode and score a reader run on a second tuning set: smb-dev2 (909 systems) or olimpic-drawn (1,392 lines).
Upstream train/predict_smt.py decode() and convert_lines() run unchanged. Only the file paths of smb-dev2 are remapped:
its manifest (read 2026-11-30) names images under /data/nfs/ruggsea and truth under a /tmp scratchpad, which this user
cannot read; the same files are in the shared folder (909 of 909 images equal by the manifest sha256, checked here again).
Scoring is score_cells.py: musicdiff, then eval.harness._ned. Run from the repo root (code142 or code136).
  <gpu env python> evalx.py decode <eval set> <run dir> ...      -> <run>/pred/<set>.tuning.jsonl
  <score env python> evalx.py score <eval set> <run dir> ...     -> <run>/score_<set>.json"""
import hashlib, json, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, "."); sys.path.insert(0, "train")
D = Path("/data/nfs/datasets/historical-omr")


def remap(r: dict) -> dict:
    if r["archive"] == "smb-dev2":
        r = {**r, "image": str(D / "datasets/smb-dev2-lmx/images" / r["image"].split("/smb-dev2-lmx/images/")[1]),
             "gt": str(D / "eval/smb-dev2/gt" / (r["page_id"] + ".musicxml"))}
    assert hashlib.sha256(open(r["image"], "rb").read()).hexdigest() == r["image_sha256"], r["page_id"]
    return r


def rows_of(eval_set: str) -> list:
    return [remap(r) for r in map(json.loads, open(f"data/eval/{eval_set}/manifest.jsonl")) if r["tier"] == "tuning"]


cmd, eval_set, runs = sys.argv[1], sys.argv[2], [Path(p) for p in sys.argv[3:]]
assert eval_set in ("smb-dev2", "olimpic-drawn")
if cmd == "decode":
    import train.predict_smt as P
    orig = P.select_rows
    P.select_rows = lambda *a, **k: [remap(r) for r in orig(*a, **k)]
    for run in runs:
        P.decode(run, eval_set, "tuning")
else:
    import predict_smt as P
    from eval import harness
    man = rows_of(eval_set)
    for run in runs:
        preds = {json.loads(l)["page_id"]: json.loads(l) for l in (run / "pred" / f"{eval_set}.tuning.jsonl").read_text().splitlines()}
        assert len(preds) == len(man), (len(preds), len(man))
        xml = run / "pred" / f"{eval_set}.tuning"; xml.mkdir(exist_ok=True)
        P.convert_lines(P.run_target(run), {r["page_id"]: preds[r["page_id"]]["lmx"] for r in man}, xml)
        rows = [r for r in man if (xml / f"{r['page_id']}.musicxml").exists()]
        with tempfile.TemporaryDirectory() as w:
            w = Path(w)
            for sub in ("gt", "pred", "out"):
                (w / sub).mkdir()
            for i, r in enumerate(rows):
                shutil.copy(r["gt"], w / "gt" / f"{i}.musicxml")
                shutil.copy(xml / f"{r['page_id']}.musicxml", w / "pred" / f"{i}.musicxml")
            p = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                                "--predicted_folder", "pred", "--output_folder", "out"], cwd=w, capture_output=True, text=True)
            assert p.returncode == 0, p.stderr[-500:]
            csvd = harness._parse_csv(w / "out" / "output.csv")
            pages = [csvd[i] for i in range(len(rows))]
        res = {"run": run.name, "eval_set": eval_set, "omr_ned": round(harness._ned(pages), 4), "n": len(pages), "missing": len(man) - len(rows),
               "hit_max_len": sum(bool(preds[r["page_id"]].get("hit_max_len")) for r in man)}
        (run / f"score_{eval_set}.json").write_text(json.dumps(res, indent=1))
        print(json.dumps(res), flush=True)
