"""NED of a subset of pages from a result file's per-page rows (no scoring, no ledger row): sum ed / sum numsyms exactly as eval/harness._ned.
usage: python ops/ned_subset.py <result.json> <pdmx_overlap_pages.txt>   (pages in the file are EXCLUDED; the rest is reported)"""
import json
import sys
sys.path.insert(0, ".")
from eval import harness
r = json.load(open(sys.argv[1]))
out = set(open(sys.argv[2]).read().split())
keep = [p for p in r["pages"] if p["page_id"] not in out]
print(json.dumps({"model": r["model"], "pages_kept": len(keep), "pages_excluded": len(r["pages"]) - len(keep),
                  "omr_ned_all": r["omr_ned"], "omr_ned_kept": harness._ned(keep)}))
