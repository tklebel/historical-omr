"""Folds accepted cells of data/sweep/catalogue-enum-1111 into ops/catalogues.tsv (T96). A cell is accepted when its last ledger verdict starts with 'accept'.
counted -> entries_total_known = total, total_source = total_url, status 'counted' (listing route in 'how'); none_available -> status 'no_total_stated';
refused -> 'refused_robots'; unreachable -> 'unreachable'. Rows keep every other column. usage: python ops/ingest_catalogue_enum.py"""
import csv
import io
import json
import os
import re
import tempfile
from pathlib import Path

R = Path(__file__).resolve().parent.parent
G = R / "data/sweep/catalogue-enum-1111"
last = {}
for l in open(G / "ledger.jsonl"):
    r = json.loads(l)
    last[r["id"]] = r.get("verdict", "")
acc = {i for i, v in last.items() if str(v).startswith("accept")}
slug = {}
for r in csv.DictReader(open(G / "cells.tsv"), delimiter="\t"):
    slug[r["id"]] = (r["name"], r["family"])
P = R / "ops/catalogues.tsv"
rows = list(csv.reader(open(P, newline=""), delimiter="\t", quoting=csv.QUOTE_NONE, quotechar="\x01"))
ix = {h: i for i, h in enumerate(rows[0])}
by_name = {(r[ix["name"]], r[ix["family"]]): r for r in rows[1:]}   # name alone is not unique (Oregon, e-codices, CPDL)
assert len(by_name) == len(rows) - 1
STATUS = {"counted": "counted", "none_available": "no_total_stated", "refused": "refused_robots", "unreachable": "unreachable"}
n = 0
for cid in sorted(acc):
    out = G / "out" / f"{cid}.tsv"
    if not out.exists() or cid not in slug:
        continue
    d = dict(zip(*[x.split("\t") for x in out.read_text().splitlines()[:2]]))
    r = by_name[slug[cid]]
    r[ix["status"]] = STATUS[d["status"]]
    r[ix["date_last"]] = "2026-11-11"
    r[ix["evidence_path"]] = f"data/sweep/catalogue-enum-1111/out/{cid}.tsv"
    r[ix["grid"]] = "catalogue-enum-1111"
    if d["status"] == "unreachable":
        r[ix["retry_after"]] = "2026-11-15"
    r[ix["why_unreached"]] = ""
    if d["status"] == "counted":
        r[ix["entries_total_known"]] = d["total"]
        r[ix["total_source"]] = d["total_url"]
    base = r[ix["how"]].split("; grid 2026-11-1")[0]   # idempotent: drop what an earlier ingest appended
    r[ix["how"]] = re.sub(r"\s+", " ", f"{base}; grid 2026-11-11: base {d['base_url']}, listing route {d['method']} {d['list_url']}. {d['note']}")
    n += 1
b = io.StringIO()
csv.writer(b, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar="\x01").writerows(rows)
fd, t = tempfile.mkstemp(dir=P.parent, prefix="catalogues.tsv.tmp")
open(fd, "w", newline="").write(b.getvalue())
os.replace(t, P)
print("folded", n, "of", len(acc), "accepted")
