"""Folds the non-spec accepted cells of data/sweep/catalogue-complete-1113 into ops/catalogues.tsv (T99). Every claim was checked by the cell's check.py against probe-log lines.
refused -> refused_robots (a logged 'robots.txt disallows'); walled -> refused_robots with why 'anti-bot wall, HTTP 403 on <url>: for Ruggero' (a page 403, stays shut);
unreachable -> unreachable, retry_after 2026-11-15; no_music_listing -> no_total_stated with the note in `how`. spec / spec_no_total are listed by ops/list_all.py.
Idempotent (the 'how' suffix after ' | complete:' is replaced). usage: python ops/ingest_complete.py"""
import csv, io, json, os, re, tempfile
from pathlib import Path
R = Path(__file__).resolve().parent.parent
G = R / "data/sweep/catalogue-complete-1113"
last = {}
for l in open(G / "ledger.jsonl"):
    j = json.loads(l); last[j["id"]] = j.get("verdict", "")
slug = {r["id"]: (r["name"], r["family"]) for r in csv.DictReader(open(G / "cells.tsv"), delimiter="\t")}
P = R / "ops/catalogues.tsv"
rows = list(csv.reader(open(P, newline=""), delimiter="\t", quoting=csv.QUOTE_NONE, quotechar="\x01"))
ix = {h: i for i, h in enumerate(rows[0])}
by = {(r[ix["name"]], r[ix["family"]]): r for r in rows[1:]}
n = 0
for cid, v in sorted(last.items()):
    f = G / "out" / f"{cid}.json"
    if not str(v).startswith("accept") or not f.exists() or cid not in slug or slug[cid] not in by:
        continue
    s = json.loads(f.read_text()); st = s["status"]
    if st in ("spec", "spec_no_total"):
        continue
    r = by[slug[cid]]
    note = re.sub(r"\s+", " ", s.get("note", ""))[:400]
    if st == "refused":
        r[ix["status"]], r[ix["why_unreached"]] = "refused_robots", f"robots.txt disallows {s['refusal_url']} (probe-log line, cell {cid})"
    elif st == "walled":
        r[ix["status"]], r[ix["why_unreached"]] = "refused_robots", f"anti-bot wall, HTTP 403 on {s['wall_url']}: stays shut, for Ruggero"
    elif st == "unreachable":
        r[ix["status"]], r[ix["why_unreached"]], r[ix["retry_after"]] = "unreachable", "no HTTP answer on 2+ probe calls (cell " + cid + ")", "2026-11-15"
    elif st == "no_music_listing":
        r[ix["status"]], r[ix["why_unreached"]] = "no_total_stated", ""
    r[ix["grid"]] = "catalogue-complete-1113"; r[ix["date_last"]] = "2026-11-13"
    base = r[ix["how"]].split(" | complete:")[0]
    r[ix["how"]] = f"{base} | complete: {st}: {note}"
    n += 1
b = io.StringIO(); csv.writer(b, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar="\x01").writerows(rows)
fd, t = tempfile.mkstemp(dir=P.parent, prefix="catalogues.tsv.tmp"); open(fd, "w", newline="").write(b.getvalue()); os.replace(t, P)
print("folded", n, "non-spec cells")
