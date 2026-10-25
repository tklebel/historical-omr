"""Stage 1b results table (issue 32) from the per-seed result jsons and decode files only.
usage: python train/stage1b_table.py   (prints markdown)
NED is all lines, and lines that stopped normally (hit_max_len false); cap hits = lines that ran to MAX_LEN."""
import json
import statistics as st
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.harness import DATA, _ned  # noqa: E402

RUNS = Path(__file__).resolve().parent / "runs"
SIZES = [8000, 16000, 32000]
SEEDS = [0, 1, 2]


def one(size, seed):
    name = f"stage1b.pdmx.n{size}"
    res = json.loads((DATA / "eval" / "results" / name / f"olimpic-scanned.tuning{'.s%d' % seed if seed else ''}.json").read_text())
    preds = {}
    for l in (RUNS / f"{name}.s{seed}" / "pred" / "olimpic-scanned.tuning.jsonl").read_text().splitlines():
        r = json.loads(l)
        preds[r["page_id"]] = r["hit_max_len"]
    stopped = [p for p in res["pages"] if not preds[p["page_id"]]]
    return res["omr_ned"], _ned(stopped), len(res["pages"]) - len(stopped), len(stopped)


def fmt(xs):
    return f"{st.mean(xs):.4f} (sd {st.stdev(xs):.4f})"


out = ["| lines | NED all lines (mean of 3 seeds) | NED lines that stopped normally | cap hits per seed (of 1,396) |", "|---|---|---|---|"]
for n in SIZES:
    rows = [one(n, s) for s in SEEDS]
    out.append(f"| {n:,} | {fmt([r[0] for r in rows])} | {fmt([r[1] for r in rows])} | {' / '.join(str(r[2]) for r in rows)} |")
print("\n".join(out))
