"""Score reader cells on the OLiMPiC scanned tuning tier, the way ops/score_manifest.py does (musicdiff, then
eval.harness._ned), and also on the tuplet lines (true score holds <time-modification, as in ops/strata_tuplet_check.py)
and the other lines. Run from the repo root with the scoring env: python <this> <run dir> [<run dir> ...]
Lines with no prediction file are counted and listed, not scored (same as score_manifest)."""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
sys.path.insert(0, ".")
from eval import harness

man = [r for r in map(json.loads, open("data/eval/olimpic-scanned/manifest.jsonl")) if r["tier"] == "tuning"]
tup = {r["page_id"]: "<time-modification" in open(r["gt"], encoding="utf-8").read() for r in man}
for run in sys.argv[1:]:
    pred = Path(run) / "pred" / "olimpic-scanned.tuning"
    rows = [r for r in man if (pred / f"{r['page_id']}.musicxml").exists()]
    with tempfile.TemporaryDirectory() as w:
        w = Path(w)
        for sub in ("gt", "pred", "out"):
            (w / sub).mkdir()
        for i, r in enumerate(rows):
            shutil.copy(r["gt"], w / "gt" / f"{i}.musicxml")
            shutil.copy(pred / f"{r['page_id']}.musicxml", w / "pred" / f"{i}.musicxml")
        p = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                            "--predicted_folder", "pred", "--output_folder", "out"], cwd=w, capture_output=True, text=True)
        assert p.returncode == 0, p.stderr[-500:]
        csvd = harness._parse_csv(w / "out" / "output.csv")
        pages = [csvd[i] for i in range(len(rows))]
    t = [pg for pg, r in zip(pages, rows) if tup[r["page_id"]]]
    o = [pg for pg, r in zip(pages, rows) if not tup[r["page_id"]]]
    res = {"run": Path(run).name, "omr_ned": round(harness._ned(pages), 4), "n": len(pages), "missing": len(man) - len(rows),
           "tuplet": round(harness._ned(t), 4), "n_tuplet": len(t), "other": round(harness._ned(o), 4), "n_other": len(o)}
    (Path(run) / "score_tuning.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res), flush=True)
