"""T154: rescore the baseline rows whose result file carries an older harness hash, under the CURRENT hash, from the stored predictions, on CPU, without writing a
ledger row or a result file (these models are not ours, and the test tier of a competitor set is a limited-look tier that the harness refuses to open again).
Uses the harness's own pieces (PLACEHOLDER for a missing or unusable prediction, musicdiff, _parse_csv, _ned, bootstrap_ci, _ground_truth_hash) exactly as
eval.harness.score does. Appends one line per row to data/eval/rescored_current_hash.jsonl (a sidecar: model, set, tier, old hash and number, new hash and number).
usage: .venv/bin/python ops/rescore_stale.py"""
import json, shutil, subprocess, sys, tempfile, time
from pathlib import Path

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from eval import harness as H

CUR = H.harness_hash()
out_file = R / "data/eval/rescored_current_hash.jsonl"
done = {(json.loads(l)["model"], json.loads(l)["eval_set"], json.loads(l)["harness_hash"]) for l in out_file.read_text().splitlines()} if out_file.exists() else set()
for line in (R / "data/eval/baselines.jsonl").read_text().splitlines():
    b = json.loads(line)
    if b["model"].startswith("zeus"):
        continue
    res_file = R / f"data/eval/results/{b['model']}/{b['eval_set']}.test.json"
    old = json.loads(res_file.read_text())
    if old["harness_hash"] == CUR or (b["model"], b["eval_set"], CUR) in done:
        continue
    rows = H.load_manifest(b["eval_set"], "test")
    pdir = R / f"data/runs/{b['model']}/{b['eval_set']}"
    pdir = pdir / "pred" if (pdir / "pred").is_dir() else pdir
    suffix = Path(rows[0]["gt"]).suffix
    with tempfile.TemporaryDirectory() as w:
        w = Path(w)
        for sub in ("gt", "pred", "out"):
            (w / sub).mkdir()
        replaced = 0
        for i, r in enumerate(rows):
            shutil.copy(r["gt"], w / "gt" / f"{i}{suffix}")
            p = pdir / f"{r['page_id']}{suffix}" if (pdir / f"{r['page_id']}{suffix}").exists() else pdir / f"{r['page_id']}.musicxml"
            if H._usable(p):
                shutil.copy(p, w / "pred" / f"{i}{suffix}")
            else:
                (w / "pred" / f"{i}{suffix}").write_text(H.PLACEHOLDER)
                replaced += 1
        proc = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt", "--predicted_folder", "pred",
                               "--output_folder", "out"], cwd=w, capture_output=True, text=True)
        assert proc.returncode == 0, proc.stderr[-400:]
        per = H._parse_csv(w / "out" / "output.csv")
    assert len(per) == len(rows)
    pages = [{"page_id": r["page_id"], "archive": r["archive"], **({"song": r["song"]} if r.get("song") else {}), **per[i]} for i, r in enumerate(rows)]
    rec = {"model": b["model"], "eval_set": b["eval_set"], "tier": "test", "n_pages": len(pages), "n_replaced_by_placeholder": replaced,
           "old_harness_hash": old["harness_hash"], "old_omr_ned": old["omr_ned"], "harness_hash": CUR, "omr_ned": H._ned(pages),
           "gt_hash": H._ground_truth_hash(rows), "old_gt_hash": old["gt_hash"], "predictions": str(pdir.relative_to(R)),
           "method": "harness pieces (musicdiff, _parse_csv, _ned), no ledger row, no result file; rescored " + time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
    with open(out_file, "a") as f:
        f.write(json.dumps(rec) + "\n")
    print(f"{b['model']:22s} {b['eval_set']:26s} old {old['omr_ned']:.4f} ({old['harness_hash'][:8]}) -> new {rec['omr_ned']:.4f} ({CUR[:8]}); replaced {replaced}/{len(rows)}; gt_hash same: {rec['gt_hash'] == old['gt_hash']}")
