"""Score one teacher's outputs on a calibration set with the eval scorer (musicdiff --ml_training_evaluation, the
same command and CSV parsing as eval/harness.py), per line, for the G7 teacher-correlation measurement.

Calibration is not an eval tier, so this does not go through harness.score and writes no eval result or ledger row.
Only lines the teacher was run on (its runs.jsonl) are scored. A line with no usable output gets the harness placeholder and is marked "no_output" so the analysis can split it off.
Output: <teacher_dir>/scores.jsonl, one row per line: page_id, no_output, ed, numsyms, gt_numsyms, errors (per category).

usage: python eval/score_calibration.py <calibration set name> <teacher_dir>
"""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.harness import PLACEHOLDER, SCORE_TIMEOUT_S, _parse_csv, _usable  # noqa: E402
from ingest import store  # noqa: E402


def main(cal_set: str, teacher_dir: Path):
    tried = {json.loads(l)["page"] for l in (teacher_dir / "runs.jsonl").read_text().splitlines()}
    rows = [r for r in map(json.loads, (store.ROOT / "calibration" / cal_set / "manifest.jsonl").read_text().splitlines())
            if r["page_id"] in tried]
    with tempfile.TemporaryDirectory(dir=teacher_dir) as work:
        work = Path(work)
        for sub in ("gt", "pred", "out"):
            (work / sub).mkdir()
        missing = set()
        for i, r in enumerate(rows):
            shutil.copy(r["gt"], work / "gt" / f"{i}.musicxml")
            pred = teacher_dir / f"{r['page_id']}.musicxml"
            if _usable(pred if pred.exists() else None):
                shutil.copy(pred, work / "pred" / f"{i}.musicxml")
            else:
                (work / "pred" / f"{i}.musicxml").write_text(PLACEHOLDER)
                missing.add(i)
        proc = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder",
                               "gt", "--predicted_folder", "pred", "--output_folder", "out"], cwd=work,
                              capture_output=True, text=True, timeout=SCORE_TIMEOUT_S)
        if proc.returncode != 0:
            sys.exit(f"musicdiff exited {proc.returncode}: {proc.stderr[-500:]}")
        per_line = _parse_csv(work / "out" / "output.csv")
    if len(per_line) != len(rows):
        sys.exit(f"scored {len(per_line)} lines of {len(rows)}; no output written")
    out = teacher_dir / "scores.jsonl"
    tmp = out.with_name(".scores.jsonl.tmp")
    tmp.write_text("".join(json.dumps({"page_id": r["page_id"], "no_output": i in missing, **per_line[i]}) + "\n"
                           for i, r in enumerate(rows)))
    tmp.replace(out)
    print(teacher_dir.name, len(rows), "lines,", len(missing), "without output, NED",
          round(sum(p["ed"] for p in per_line.values()) / sum(p["numsyms"] for p in per_line.values()), 4))


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
