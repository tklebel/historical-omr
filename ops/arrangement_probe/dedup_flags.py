"""Which verified versions are also in the deduplicated pool (subset:deduplicated True)."""
import csv, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "ops/arrangement_probe")); sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT / "train"))
from find_versions import read_pool, OUT
pool, _ = read_pool()
d = {r["mxl"].lstrip("./"): r["subset:deduplicated"] for r in pool}
v = [h for h in csv.DictReader(open(OUT / "versions_hand.tsv"), delimiter="\t") if h["verdict"] == "version"]
for h in v: print(h["work"], h["mxl"][-12:], "deduplicated=" + d[h["mxl"].lstrip("./")])
print("in the deduplicated pool:", sum(d[h["mxl"].lstrip("./")] == "True" for h in v), "of", len(v))
