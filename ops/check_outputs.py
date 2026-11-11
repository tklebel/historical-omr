"""Outputs must equal the done list before a ledger row (D-2026-11-11-l, after dynaword overwrote 26,620 pages when a part number came from a count).
usage: check_outputs.py [DIR ...]   default: every data/datasets/*/ with train.jsonl and every data/pagecls/chunks/*/ with manifest.jsonl.
dataset dir: every image named in train.jsonl exists on disk (missing), images on disk that no row names are counted (extra, reported not failed: dropped lines);
pagecls chunk: manifest src names == files in img/ exactly. Exit 1 on any missing image or any manifest/img difference."""
import json
import sys
from pathlib import Path

R = Path(__file__).resolve().parent.parent


def check(d: Path) -> tuple:
    if (d / "manifest.jsonl").exists():
        rows = [json.loads(l) for l in open(d / "manifest.jsonl")]
        labels = R / "data/pagecls/labels" / (d.name + ".jsonl")
        if not (d / "img").exists() and labels.exists():   # labelled chunk, local images deleted: the labels must cover the manifest items
            want, got = {r["item"] for r in rows}, {json.loads(l)["item"] for l in open(labels)}
            return len(want), len(want - got), len(got - want), "manifest vs labels"
        want = {Path(r["src"]).name for r in rows}
        have = {p.name for p in (d / "img").glob("*")}
        return len(want), len(want - have), len(have - want), "manifest"
    rows = [json.loads(l) for l in open(d / "train.jsonl")]
    if not rows or "image" not in rows[0]:
        return len(rows), 0, 0, "train.jsonl without images (nothing to check)"
    want = {r["image"] for r in rows if "image" in r}
    have = {str(p) for p in (d / "images").rglob("*.png")}
    return len(want), sum(1 for w in want if not Path(w).exists()), len(have - want), "train.jsonl"


if __name__ == "__main__":
    dirs = [Path(a) for a in sys.argv[1:]] or sorted(p.parent for p in [*(R / "data/datasets").glob("*/train.jsonl"), *(R / "data/pagecls/chunks").glob("*/manifest.jsonl")])
    bad = 0
    for d in dirs:
        n, miss, extra, kind = check(d)
        print(f"{d.name}: {kind} lists {n}, missing {miss}, extra {extra}")
        bad += miss > 0 or (kind.startswith("manifest") and extra > 0)
    sys.exit(1 if bad else 0)
