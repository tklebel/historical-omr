"""Score a small folder of MusicXML pairs (gt/ and pred/, same file names) with the frozen scorer's own comparison: musicdiff on the pairs,
then eval.harness._parse_csv and _ned. Writes no ledger and no result file; not a result.
usage: python ops/score_sample.py samples/olimpic_scanned_20"""
import subprocess, sys, tempfile, shutil
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval import harness

d = Path(sys.argv[1])
names = sorted(p.name for p in (d / "gt").glob("*.musicxml"))
with tempfile.TemporaryDirectory() as w:
    w = Path(w)
    for sub in ("gt", "pred", "out"):
        (w / sub).mkdir()
    for i, n in enumerate(names):
        shutil.copy(d / "gt" / n, w / "gt" / f"{i}.musicxml")
        shutil.copy(d / "pred" / n, w / "pred" / f"{i}.musicxml")
    r = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                        "--predicted_folder", "pred", "--output_folder", "out"], cwd=w, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr[-500:]
    pages = [harness._parse_csv(w / "out" / "output.csv")[i] for i in range(len(names))]
print(f"OMR-NED {harness._ned(pages):.4f} on {len(pages)} lines (sample scorer; scoring-code hash of the full scorer {harness.harness_hash()})")
