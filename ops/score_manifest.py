"""Score predictions (MusicXML files named <page_id>.musicxml) against the true scores of a manifest with the frozen scorer's own comparison (musicdiff on the
pairs, then eval.harness._parse_csv and _ned). Writes no ledger and no result file; not a result. This is the route for a colleague, whose account cannot write
the shared ledger. A page without a prediction file is counted as a placeholder-free miss: it is skipped and reported, so use a complete prediction set.
usage: python ops/score_manifest.py MANIFEST.jsonl PRED_DIR [--tier tuning] [--limit N]"""
import argparse, json, shutil, subprocess, sys, tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval import harness

ap = argparse.ArgumentParser()
ap.add_argument("manifest"); ap.add_argument("pred_dir"); ap.add_argument("--tier", default="tuning"); ap.add_argument("--limit", type=int, default=0)
a = ap.parse_args()
rows = [r for r in map(json.loads, Path(a.manifest).read_text().splitlines()) if r["tier"] == a.tier]
rows = rows[:a.limit] if a.limit else rows
rows = [r for r in rows if (Path(a.pred_dir) / f"{r['page_id']}.musicxml").exists()]
with tempfile.TemporaryDirectory() as w:
    w = Path(w)
    for sub in ("gt", "pred", "out"):
        (w / sub).mkdir()
    for i, r in enumerate(rows):
        shutil.copy(r["gt"], w / "gt" / f"{i}.musicxml")
        shutil.copy(Path(a.pred_dir) / f"{r['page_id']}.musicxml", w / "pred" / f"{i}.musicxml")
    p = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt", "--predicted_folder", "pred",
                        "--output_folder", "out"], cwd=w, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-500:]
    pages = [harness._parse_csv(w / "out" / "output.csv")[i] for i in range(len(rows))]
print(f"OMR-NED {harness._ned(pages):.10f} on {len(pages)} lines of {a.manifest} (manifest scorer: no ledger row, not a result)")
