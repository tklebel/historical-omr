"""Check grid search output against what was actually requested: a row's "probe" must match a call in
data/polite/probe_log.jsonl (same URL, same status or refusal). A row claiming a probe nobody made is fabricated.

usage: python registry/sweep/grid_check.py data/sweep/grid/out_NN.jsonl ...
  -> per file: rows, verified probes, unverified (claimed but not in the log), not probed, "none found" lines;
     and each unverified row. Exit 1 if any file has an unverified row.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
log = [json.loads(l) for l in open(ROOT / "data" / "polite" / "probe_log.jsonl")]
seen = {}
for r in log:
    seen.setdefault(r["url"].rstrip("/"), set()).add("refused" if "refused" in r else str(r.get("status", r.get("error"))))

bad_any = False
for f in sys.argv[1:]:
    rows = [json.loads(l) for l in open(f) if l.strip().startswith("{")]
    n = {"rows": len(rows), "verified": 0, "unverified": 0, "not_probed": 0, "none_found": 0}
    bad = []
    for r in rows:
        if r.get("name") is None:
            n["none_found"] += 1
            continue
        p = str(r.get("probe"))
        if p == "not_probed":
            n["not_probed"] += 1
        elif p in seen.get((r.get("url") or "").rstrip("/"), set()):
            n["verified"] += 1
        else:
            n["unverified"] += 1
            bad.append(r)
    print(f, json.dumps(n))
    for r in bad:
        print("  UNVERIFIED", r.get("probe"), r.get("url"), "|", r.get("name"))
    bad_any |= bool(bad)
sys.exit(1 if bad_any else 0)
