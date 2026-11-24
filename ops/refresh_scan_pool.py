"""T172: refresh data/pools/scans.jsonl so it lists every unlabelled scan page in data/store.
Sources: (a) the page ledgers firewall/pool.py reads, (b) every image sidecar in data/store (library, item_id,
page_index, rights are in the sidecar). Rows keyed (library, item_id, page_index); the ledger row wins.
Pages of books in firewall/excluded_source_items.txt go to data/pools/scans_excluded.jsonl, never to scans.jsonl.
Idempotent: same inputs, same output. Atomic: temp + rename. The old scans.jsonl is kept once as scans.jsonl.before-1124.
usage: python ops/refresh_scan_pool.py [--dry]    -> writes stats json to data/pools/scans_refresh.stats.json"""
import json, os, shutil, sys
from collections import Counter
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from firewall import pool
from ingest import store

STORE, POOLS = R / "data/store", R / "data/pools"
OUT, EXC, STATS = POOLS / "scans.jsonl", POOLS / "scans_excluded.jsonl", POOLS / "scans_refresh.stats.json"
OLD = POOLS / "scans.jsonl.before-1124"
dry = "--dry" in sys.argv

def atomic(path, text):
    tmp = path.with_name("." + path.name + ".tmp"); tmp.write_text(text); os.replace(tmp, path)

libs = pool.scan_libraries(); excluded = pool.excluded_items()
rows = {}                         # (lib,item,page) -> row
src = Counter()
for lib in libs:
    for r in store.Ledger(f"scans_pages_{lib}").latest().values():
        if r["status"] == "done":
            rows[(lib, r["item_id"], r["page_index"])] = dict(library=lib, item_id=r["item_id"], page_index=r["page_index"], sha=r["sha"], rights=r.get("rights", ""))
            src["ledger"] += 1
unmapped, missing, disagree, nonscan = [], [], [], Counter()
for a in sorted(os.listdir(STORE)):
    for n in sorted(os.listdir(STORE / a)):
        for f in os.scandir(STORE / a / n):
            if not f.name.endswith(".json"): continue
            d = json.load(open(f.path)); sha = f.name[:-5]
            if d.get("kind") not in store.IMAGE_KINDS: nonscan["non-image sidecar"] += 1; continue
            if d.get("library") not in libs: nonscan[f"image, library {d.get('library')}"] += 1; continue
            if not (d.get("item_id") and isinstance(d.get("page_index"), int)): unmapped.append(sha); continue
            if d.get("sha256") != sha: disagree.append(sha); continue
            if not os.path.exists(STORE / a / n / sha): missing.append(sha); continue
            k = (d["library"], d["item_id"], d["page_index"])
            new = dict(library=k[0], item_id=k[1], page_index=k[2], sha=sha, rights=d.get("rights", ""))
            if k in rows:
                if rows[k]["sha"] != sha: disagree.append(sha)
            else:
                rows[k] = new; src["store-only"] += 1
keep, exc = [], []
for k in sorted(rows):
    (exc if pool.source_key(k[0], k[1]) in excluded else keep).append(rows[k])
ids = {k.split(":", 1)[1] for k in excluded}
assert not [r for r in keep if r["item_id"] in ids], "excluded item id in pool"
absent = [r["sha"] for r in keep + exc if not (STORE / r["sha"][:2] / r["sha"][2:4] / r["sha"]).exists()]
before = Counter(json.loads(l)["library"] for l in open(OUT)) if OUT.exists() else Counter()
stats = dict(rows_after=Counter(r["library"] for r in keep), rows_before=before, excluded=len(exc), excluded_per_lib=Counter(r["library"] for r in exc),
             excluded_items=len({(r["library"], r["item_id"]) for r in exc}), unmapped=len(unmapped), missing_file=len(missing) + len(absent),
             sha_disagree=len(disagree), distinct_sha=len({r["sha"] for r in keep}), distinct_sha_excluded=len({r["sha"] for r in exc}),
             rights=Counter(r["rights"] for r in keep), sources=src, skipped_nonscan=nonscan, n_rows=len(keep))
print(json.dumps(stats, indent=1))
if dry: sys.exit()
assert not (unmapped or missing or absent), "unmapped or missing files: fix before writing"
if OUT.exists() and not OLD.exists(): shutil.copy2(OUT, OLD)
atomic(EXC, "".join(json.dumps({**r, "reason": "excluded source item"}) + "\n" for r in exc))
atomic(OUT, "".join(json.dumps(r) + "\n" for r in keep))
atomic(STATS, json.dumps(stats, indent=1) + "\n")
atomic(POOLS / "scans.summary.json", json.dumps({"pool": "scans", "n_rows": len(keep), "per_source": dict(stats["rows_after"]),
       "dropped": {f"{l}: excluded source item": c for l, c in stats["excluded_per_lib"].items()},
       "excluded_source_items": "firewall/excluded_source_items.txt", "n_excluded_items": len(excluded),
       "refreshed_by": "ops/refresh_scan_pool.py (T172, 2026-11-24)"}, indent=1) + "\n")
