"""Dry check for issue #142: line counts drawn by train_smt.select() for each arm (CPU, no training)."""
import sys, collections
sys.path.insert(0, "train")
sys.argv = ["x"]
import train_smt as T
A = "rendered-plus-verovio-lmx:64090,rendered-plus-musescore-lmx:64440"
for name, rec, n in [("arm2 A+B", "olimpic-synthetic-lmxplus:8219," + A, 136749), ("arm1/arm3 B", "olimpic-synthetic-lmxplus:1", 8219)]:
    for src in rec.split(","):
        s = src.split(":")[0]
        pool = sum(1 for _ in open(T.DATASETS / s / "train.jsonl")); ex = len(T.excluded(s.removesuffix("-lmx")))
        print(f"  {s}: {pool} lines, {ex} excluded ids")
    rows = T.select(rec, n)
    print(name, len(rows), dict(collections.Counter(r["source"] for r in rows)), "lmxplus field in all:", all("lmxplus" in r for r in rows))
