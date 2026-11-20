"""T116: one line per library per day in ops/scan_pool_counts.tsv (date, library, pages in data/pools/scans.jsonl, total of the day). Idempotent: a day already written is not written twice.
usage: python ops/scan_pool_counts.py     (run once a day, by the loop tick)"""
import collections, json, os, time
from pathlib import Path

R = Path(__file__).resolve().parent.parent
OUT = R / "ops/scan_pool_counts.tsv"
day = time.strftime("%Y-%m-%d", time.gmtime())
n = collections.Counter(json.loads(l)["library"] for l in open(R / "data/pools/scans.jsonl"))
old = OUT.read_text() if OUT.exists() else "date\tlibrary\tpages\ttotal\n"
if not any(l.startswith(day + "\t") for l in old.splitlines()):
    tmp = OUT.with_name(OUT.name + ".tmp")
    tmp.write_text(old + "".join(f"{day}\t{lib}\t{c}\t{sum(n.values())}\n" for lib, c in sorted(n.items())))
    os.replace(tmp, OUT)
print(OUT.read_text().splitlines()[-1])
