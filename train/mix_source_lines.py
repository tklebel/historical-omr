"""Mix of the per-source training lines (T111): data/datasets/src-mix-<N>/train.jsonl, N lines, none in a source's leak or work exclusion.
One row per ekern text (first source in name order keeps it). Fair share: sources are filled evenly (water-filling), a small source gives all its usable lines and the rest is shared by the larger ones.
usage: python train/mix_source_lines.py [--n 32000]
"""
import argparse, glob, json, os, random
from pathlib import Path

DATASETS = Path(__file__).resolve().parent.parent / "data/datasets"


def excluded(src):   # same rule as train_smt.excluded (importing train_smt needs torch)
    out = set(json.loads((DATASETS / src / "leak_check.json").read_text())["excluded"])
    work = DATASETS / src / "work_exclusion.json"
    return out | set(json.loads(work.read_text())["excluded_lines"]) if work.exists() else out

ap = argparse.ArgumentParser(); ap.add_argument("--n", type=int, default=32000); a = ap.parse_args()
pools, seen = {}, set()
for d in sorted(glob.glob(str(DATASETS / "src-*"))):
    src = Path(d).name
    if src.startswith("src-mix") or not (Path(d) / "train.jsonl").exists() or not (Path(d) / "leak_check.json").exists():
        continue
    skip = excluded(src)
    pool = sorted((r for r in map(json.loads, open(Path(d) / "train.jsonl")) if r["id"] not in skip), key=lambda r: r["id"])
    random.Random(0).shuffle(pool)
    pool = [r for r in pool if r["ekern"] not in seen and not seen.add(r["ekern"])]   # one row per ekern text across all sources
    if pool:
        pools[src] = pool
assert sum(map(len, pools.values())) >= a.n, "not enough usable lines"
take, left = {}, a.n
todo = sorted(pools, key=lambda s: len(pools[s]))
for i, s in enumerate(todo):
    take[s] = min(len(pools[s]), left // (len(todo) - i)); left -= take[s]
rows = [{**r, "source": s} for s in todo for r in pools[s][:take[s]]]
out = DATASETS / f"src-mix-{a.n // 1000}k"; out.mkdir(exist_ok=True)
tmp = out / "train.jsonl.tmp"
tmp.write_text("".join(json.dumps(r) + "\n" for r in rows)); os.replace(tmp, out / "train.jsonl")
(out / "mix_report.json").write_text(json.dumps({"n": len(rows), "per_source": take, "usable": {s: len(p) for s, p in pools.items()}}, indent=1))
print(len(rows), "lines from", len(take), "sources")
