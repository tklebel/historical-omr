"""Eval works per composer surname and PDMX pool rows with that surname (read-only)."""
import csv, sys, collections, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "ops/arrangement_probe"))
from find_versions import eval_work_list, PDMX, _fold, surname
csv.field_size_limit(1 << 30)
works = eval_work_list()
ew = collections.Counter(surname(w["composer"]) for w in works)
n = collections.Counter()
for r in csv.DictReader(open(PDMX / "PDMX.csv", newline="")):
    if r["n_tracks"] != "1" or r["license_conflict"] != "False" or r["subset:all_valid"] != "True": continue
    ws = set(re.findall(r"[a-z]+", _fold(" ".join([r["composer_name"], r["artist_name"], r["title"]]))))
    for s in ew:
        if s in ws: n[s] += 1
for s, c in ew.most_common(): print(s, c, n[s])
