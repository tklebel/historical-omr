"""Build the coverage grid (kind of source x country) from registry/places.jsonl.

Each place goes into every (country, kind) cell its own evidence supports: country from the drafted row, else the
host's country-code domain; kinds from its content field and keywords in its name and notes. A cell with no place is
EMPTY and is the work list for the search pass (registry/sweep/brief_grid.md). Libraries that RISM records as
holding digitised music (registry/sweep/rism_holders.jsonl) are added to the cells of their country and kinds. Places whose country is unknown
(.org/.com hosts with no drafted country) are listed apart, not guessed.

usage: python registry/build_grid.py  -> registry/grid.jsonl (one line per non-empty cell),
                                         registry/grid_empty.tsv (country, kind), summary line
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
KINDS = ["printed_scores", "manuscripts", "chant_liturgical", "tablature", "early_printed_partbooks",
         "opera_libretti_scores", "folk_ethnographic", "band_military", "publishers_archives",
         "machine_readable_scores", "omr_datasets"]
KEYWORDS = {
    "chant_liturgical": r"chant|cantus|liturg|gradual|antiphon|gregorian|neume|psalter|hymn",
    "tablature": r"tablature|tabulatur|lute|laute|vihuela|intavolatura",
    "early_printed_partbooks": r"partbook|stimmb|cinquecentin|early print|frühdruck|fruhdruck|16th|17th|mensural",
    "opera_libretti_scores": r"opera|oper\b|libretto|libretti|theatre|theater",
    "folk_ethnographic": r"folk|volks|ethno|traditional|lied(er)?bank|song collection",
    "band_military": r"band music|military|militär|militar|brass band|wind band",
    "publishers_archives": r"publisher|verlag|edition house|music publishing|sheet music collection",
    "machine_readable_scores": r"\bmei\b|\*\*kern|humdrum|musicxml|midi|symbolic|encoded|music21",
    "omr_datasets": r"\bomr\b|optical music|dataset|benchmark|deepscores|muscima|primus|grandstaff",
}
CONTENT = {"scans_printed": ["printed_scores"], "scans_manuscript": ["manuscripts"],
           "scans_both": ["printed_scores", "manuscripts"], "symbolic": ["machine_readable_scores"],
           "paired": ["omr_datasets"], "printed": ["printed_scores"], "manuscript": ["manuscripts"],
           "both": ["printed_scores", "manuscripts"], "chant": ["chant_liturgical"], "mensural": ["early_printed_partbooks"]}
GENERIC_TLDS = {"org", "com", "net", "info", "io", "edu", "gov", "int", "eu", "digital", "museum"}
TLD_FIX = {"uk": "GB", "su": "RU"}


def countries() -> dict[str, str]:
    rows = [l.rstrip("\n").split("\t") for l in open("/usr/share/zoneinfo/iso3166.tab") if not l.startswith("#")]
    return {c: n for c, n in rows}


def country_of(p: dict, iso: dict) -> str | None:
    c = (p.get("country") or "").upper().strip()
    c = TLD_FIX.get(c.lower(), c)
    if c in iso:
        return c
    tld = p["host"].rsplit(".", 1)[-1]
    if p["host"].endswith(".gov") or p["host"].endswith(".edu"):
        return "US"
    if tld in GENERIC_TLDS:
        return None
    c = TLD_FIX.get(tld, tld.upper())
    return c if c in iso else None


def kinds_of(p: dict) -> list[str]:
    out = {"omr_datasets"} if p.get("ground_truth") else set()
    for k in ("content", "notation"):
        out.update(CONTENT.get(p.get(k) or "", []))
    text = " ".join(str(p.get(k) or "") for k in ("name", "status_reason", "est_basis", "count_pending", "kind")).lower()
    out.update(k for k, pat in KEYWORDS.items() if re.search(pat, text))
    if not out and p.get("status") != "not_worth":
        out.add("printed_scores")   # a music place with no stated kind: printed scores is the default holding
    return sorted(out)


iso = countries()
places = [json.loads(l) for l in open(ROOT / "registry" / "places.jsonl")]
cells: dict[tuple, list] = {}
unplaced = []
for p in places:
    if p.get("status") == "not_worth":
        continue
    c = country_of(p, iso)
    entry = {"host": p["host"], "name": p.get("name"), "status": p.get("status"), "gt_exact_pages": p.get("gt_exact_pages"),
             "gt_other_edition_pages": p.get("gt_other_edition_pages"), "scan_only_pages": p.get("scan_only_pages"),
             "est_pages": p.get("est_pages")}
    if c is None:
        unplaced.append(entry)
        continue
    for k in kinds_of(p):
        cells.setdefault((c, k), []).append(entry)

# libraries holding digitised music according to RISM (registry/rism_holders.py), one entry per library and kind
rism = ROOT / "registry" / "sweep" / "rism_holders.jsonl"
for r in (json.loads(l) for l in open(rism)) if rism.exists() else []:
    if r["country"] not in iso:
        continue
    for k, n in r["kinds"].items():
        cells.setdefault((r["country"], k), []).append(
            {"rism_siglum": r["siglum"], "name": r["name"], "rism_digitised_sources_of_kind": n,
             "main_hosts": list(r["hosts"])[:3], "evidence": "RISM export 2026-10-01, 593/650/240 fields"})

# grid search rows (registry/sweep/grid_found.jsonl: copied from data/sweep/grid/out_*.jsonl after grid_check.py passed)
searched_none: dict[tuple, str] = {}
found = ROOT / "registry" / "sweep" / "grid_found.jsonl"
for r in (json.loads(l) for l in open(found)) if found.exists() else []:
    if r.get("kind") not in KINDS or r.get("country") not in iso:
        continue
    if r.get("name") is None:
        note = r.get("note") or ""
        if "not searched" not in note.lower():   # a null row that says the kind was not searched is no evidence of absence
            searched_none[(r["country"], r["kind"])] = note or "none found"
    else:
        cells.setdefault((r["country"], r["kind"]), []).append(
            {k: r.get(k) for k in ("name", "url", "ground_truth", "institution_type", "probe", "note")} | {"evidence": "grid search, probe verified against request log"})
searched_countries = {r["country"] for r in (json.loads(l) for l in open(found))} if found.exists() else set()

with open(ROOT / "registry" / "grid.jsonl", "w") as f:
    for (c, k), es in sorted(cells.items()):
        f.write(json.dumps({"country": c, "kind": k, "sources": es}, ensure_ascii=False) + "\n")
    f.write(json.dumps({"country": None, "kind": "unplaced_international_or_unknown", "sources": unplaced}, ensure_ascii=False) + "\n")
empty = [(c, k) for c in iso for k in KINDS if (c, k) not in cells]
def why_empty(c, k):
    if (c, k) in searched_none:
        return "searched, none found: " + searched_none[(c, k)].replace("\t", " ").replace("\n", " ")
    return "country searched in general, this kind not specifically: pending" if c in searched_countries else "pending: engine"
(ROOT / "registry" / "grid_empty.tsv").write_text("".join(f"{c}\t{k}\t{why_empty(c, k)}\n" for c, k in empty))
print(json.dumps({"countries": len(iso), "kinds": len(KINDS), "cells": len(iso) * len(KINDS), "filled": len(cells),
                  "empty": len(empty), "empty_searched_none": sum(1 for c, k in empty if (c, k) in searched_none),
                  "empty_country_searched_kind_not": sum(1 for c, k in empty if c in searched_countries and (c, k) not in searched_none),
                  "empty_pending_engine": sum(1 for c, k in empty if c not in searched_countries), "countries_with_any": len({c for c, _ in cells}), "unplaced_places": len(unplaced)}))
