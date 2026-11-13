"""Writes ops/crawl_queue.tsv for the central crawl scheduler (supervisor/CRAWL_SCHEDULER_SPEC.md): one row per fetchable catalogue.
Fetchable = catalogue with an accepted listing spec (data/sweep/catalogue-list-1112/out/<id>.json, status spec) whose listing is not finished
(status counted or partial in ops/catalogues.tsv); robots-refused, unreachable and no-total catalogues are not rows.
Columns: host (unit key: the catalogue id), est_items (whole-catalogue entry count: an upper bound for music, an estimate), netloc, kind (family),
transfer (polite = page-by-page listing through probe.py; no bulk downloads are queued: symbolic corpora are fetched by jobs/fetch_*), name. Biggest first."""
import csv, json
from pathlib import Path
from urllib.parse import urlsplit
R = Path(__file__).resolve().parent.parent
G = R / "data/sweep/catalogue-list-1112"
slug = {}
for g in ("catalogue-enum-1111", "catalogue-complete-1113"):
    slug.update({r["id"]: (r["name"], r["family"]) for r in csv.DictReader(open(R / "data/sweep" / g / "cells.tsv"), delimiter="\t")})
last = {}   # latest listing outcome per catalogue: a stop at the page cap or on an http error is worth another run (cap 2000), the other stops are not
for l in open(R / "data/enumerations/summary.jsonl"):
    d = json.loads(l); last[d["catalogue"]] = d.get("stopped", "error")
retry = lambda cid: last.get(cid) is not None and (last[cid] in ("cap", "error") or last[cid].startswith("http_"))
cat = {(r["name"], r["family"]): r for r in csv.DictReader(open(R / "ops/catalogues.tsv"), delimiter="\t", quoting=csv.QUOTE_NONE, quotechar="\x01")}
rows = []
specs = {f.stem: f for f in (G / "out").glob("*.json")}
specs.update({f.stem: f for f in (R / "data/sweep/catalogue-complete-1113/out").glob("*.json")})   # newer grid wins
for cid, f in sorted(specs.items()):
    s = json.loads(f.read_text())
    if s.get("status") not in ("spec", "spec_no_total") or cid not in slug or slug[cid] not in cat or not retry(cid): continue
    c = cat[slug[cid]]
    if c["status"] not in ("counted", "partial"): continue
    rows.append((cid, int(s.get("hits") or 0), urlsplit(s["page1_url"]).netloc, c["family"], "polite", c["name"]))
rows.sort(key=lambda r: -r[1])
with open(R / "ops/crawl_queue.tsv", "w") as o:
    o.write("host\test_items\tnetloc\tkind\ttransfer\tname\n")
    for r in rows: o.write("\t".join(map(str, r)) + "\n")
print(len(rows), "rows,", sum(r[1] for r in rows), "estimated items")
