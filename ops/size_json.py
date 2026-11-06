"""Writes SIZE.json: size of the music corpus in pages of score, measured and estimated. usage: python ops/size_json.py
Pages = measures / MEASURES_PER_PAGE (a printed page holds about 4 systems of 6 measures)."""
import csv, json, os, re, datetime
from pathlib import Path

root = Path(__file__).resolve().parent.parent
MEASURES_PER_PAGE = 24
count_measures = re.compile(rb"<measure[ >]")

def measures(path):
    return len(count_measures.findall(path.read_bytes()))

def measures_first_part(path):
    """measures of the first <part> only: a measure counted once per score, not once per instrument"""
    b = path.read_bytes()
    i = b.find(b"<part ")
    j = b.find(b"</part>", i)
    return len(count_measures.findall(b[i:j])) if i >= 0 and j > i else 0

# 11-06 audit: sources outside every total. duplicates: drop_id of docs/DUPLICATE_SOURCES.tsv; collabscore: its repo holds output of other OMR
# systems next to the ground truth and it is an evaluation set (data/eval/collabscore), so none of it is training data (D-2026-11-06-d).
OUTSIDE_TOTALS = {"github.com-ef467553"}
def duplicate_ids():
    return {l.split("\t")[1] for l in (root / "docs/DUPLICATE_SOURCES.tsv").read_text().splitlines()[1:] if l}

def failed_both_formats():
    """sources whose kern and LMX both fail the round trip (docs/CONVERSION_EXCLUSIONS.tsv): outside every total"""
    fmts = {}
    for line in (root / "docs/CONVERSION_EXCLUSIONS.tsv").read_text().splitlines()[1:]:
        f = line.split("\t")
        fmts.setdefault(f[0], set()).add(f[1])
    return {i for i, v in fmts.items() if {"kern", "lmx"} <= v}

def converted():
    per_source, files = {}, 0
    skip = failed_both_formats() | OUTSIDE_TOTALS | duplicate_ids()
    for xml_dir in sorted((root / "data/converted").glob("*/xml")):   # every converted source; report.json exists only for the first 22 (convert_sources writes summary.json)
        xmls = list(xml_dir.glob("*.musicxml"))
        m = sum(measures(p) for p in xmls)
        m1 = sum(measures_first_part(p) for p in xmls)
        if not xmls or xml_dir.parent.name in skip:
            continue
        per_source[xml_dir.parent.name] = {"files": len(xmls), "measures": m, "pages": round(m / MEASURES_PER_PAGE), "measures_per_score": m1, "pages_per_score": round(m1 / MEASURES_PER_PAGE)}
        files += len(xmls)
    return per_source, files

def downloaded(stage_rows):
    out = {}
    for r in stage_rows:
        d = root / r["evidence"]
        n = b = 0
        for dp, _, fs in os.walk(d):
            for f in fs:
                n += 1
                b += os.path.getsize(os.path.join(dp, f))
        out[r["id"]] = {"stage": r["stage"], "files": n, "bytes": b}
    return out

states = {r["id"]: r for r in csv.DictReader(open(root / "data/sweep/funnel.tsv.acquire.tsv"), delimiter="\t")}
stage_rows = list(csv.DictReader(open(root / "data/sweep/funnel_stage.tsv"), delimiter="\t"))
conv, conv_files = converted()
conv_pages = sum(s["pages"] for s in conv.values())
conv_pages_per_score = sum(s["pages_per_score"] for s in conv.values())
pages_per_file = conv_pages / conv_files if conv_files else None
dl = downloaded(stage_rows)
staged = {r["id"] for r in stage_rows}
pending = [r for i, r in states.items() if r["state"] in ("to_download", "needs_access") and i not in staged]
items = sum(int(r["est_items"] or 0) for r in pending)
doc = {
    "at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
    "unit": "pages of score (measures / %d); target tokens not measured yet, no ekern text exists" % MEASURES_PER_PAGE,
    "converted_measured": {"pages": conv_pages, "pages_counting_each_measure_once_per_score": conv_pages_per_score, "files": conv_files, "sources": len(conv), "per_source": conv},
    "downloaded_measured": {"sources": len(dl), "files": sum(v["files"] for v in dl.values()), "bytes": sum(v["bytes"] for v in dl.values()), "per_source": dl},
    "potential_found": {
        "sources": len(pending), "items": items,
        "pages": round(items * pages_per_file) if pages_per_file else None,
        "method": "sum of est_items over funnel rows in to_download or needs_access that have no stage row yet (item counts come from the finding step, not measured), times measured pages per converted file (%.2f)" % (pages_per_file or 0),
    },
    "method": "converted = measures counted in data/converted/*/xml/*.musicxml; downloaded = files and bytes in the evidence dir of each funnel_stage.tsv row; one item is assumed to be one file",
}
tmp = root / "SIZE.json.tmp"
tmp.write_text(json.dumps(doc, indent=1))
tmp.replace(root / "SIZE.json")
print({k: doc[k] for k in ("at",)}, "converted pages", conv_pages, "files", conv_files, "| downloaded sources", len(dl), "| potential pages", doc["potential_found"]["pages"], "from items", items)
