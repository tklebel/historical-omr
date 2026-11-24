"""T174: fetch IA item metadata for the 2,876 items of the pool and the store sidecars, through ingest.polite only. Resumable, atomic."""
import json, os, sys, time
from pathlib import Path
from urllib.parse import quote
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from ingest import polite

OUT = R / "data/scans/internet_archive/meta"
LIST = R / "tmp/t174_items.txt"

def item_ids():
    if LIST.exists():
        return LIST.read_text().split()
    ids, pool = set(), set()
    for l in open(R / "data/pools/scans.jsonl"):
        r = json.loads(l); pool.add(r["sha"])
        if r["library"] == "internet_archive": ids.add(r["item_id"])
    for a in os.scandir(R / "data/store"):
        for d in os.scandir(a.path):
            for f in os.scandir(d.path):
                if f.name.endswith(".json") and f.name[:-5] not in pool:
                    j = json.load(open(f.path))
                    if j["library"] == "internet_archive": ids.add(j["item_id"])
    ids = sorted(ids)
    LIST.write_text("\n".join(ids) + "\n")
    return ids

ids = item_ids()
print(f"{len(ids)} items", flush=True)
assert len(ids) == 2876, len(ids)
http = polite.Polite()
t0, n, done = time.time(), 0, 0
for i in ids:
    dst = OUT / f"{i}.json"
    if dst.exists(): done += 1; continue
    r = http.get(f"https://archive.org/metadata/{quote(i)}")   # HostTripped / Refused propagate: stop
    if r.status_code != 200:
        print(f"{time.strftime('%H:%M:%S')} {i} HTTP {r.status_code}, skipped", flush=True); continue
    tmp = OUT / f".{i}.json.tmp"
    tmp.write_text(r.text); os.replace(tmp, dst)
    n += 1
    if n % 100 == 0: print(f"{time.strftime('%H:%M:%S')} fetched {n} this run, {n/(time.time()-t0):.2f}/s", flush=True)
print(f"done: {n} fetched this run, {done} already present, {n/max(time.time()-t0,1e-9):.2f}/s", flush=True)
