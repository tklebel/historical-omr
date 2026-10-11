"""Which test pages come from works that are also in PDMX (DECISIONS 2026-10-11 "PDMX contains some works from our
OpenScore test sets"). A PDMX row and a test page are the same work when their firewall work keys (composer + title,
firewall.keys.work_keys) intersect. Any model trained on PDMX may have seen those works, so results are reported on
the full set and on the "PDMX-clean" pages outside this list.

usage: python ops/pdmx_overlap.py <PDMX.csv>  ->  data/eval/pdmx_overlap.json {eval_set: {"works": [...], "pages": [...]}}
"""
import csv
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.keys import work_keys  # noqa: E402

csv.field_size_limit(1 << 30)
pdmx_keys = set()
for row in csv.DictReader(open(sys.argv[1], newline="")):
    for title in {row["title"], row["song_name"]} - {""}:
        pdmx_keys |= work_keys({"composer": row["composer_name"] or row["artist_name"], "title": title})

out = {}
for line in (ROOT / "eval" / "eval_works.jsonl").read_text().splitlines():
    w = json.loads(line)
    if work_keys({"composer": w["composer"], "title": w["firewall_title"]}) & pdmx_keys:
        hit = out.setdefault(w["eval_set"], {"works": [], "pages": []})
        hit["pages"].append(w["page_id"])
        if w["firewall_title"] not in hit["works"]:
            hit["works"].append(w["firewall_title"])
(ROOT / "data" / "eval" / "pdmx_overlap.json").write_text(json.dumps(out, indent=1))
for s, hit in out.items():
    print(s, len(hit["pages"]), "pages from", len(hit["works"]), "works:", hit["works"])
