"""pi-grid check for the source-search grid (data/sweep/find): accept a cell's TSV only if every claim is in
data/polite/probe_log.jsonl under this cell (task == GRID_TASK == cell id) since the attempt began.
- each source row: its url was fetched by this cell with status 200; items needs an items_url fetched 200 by this cell;
  transcribed/access in their word lists; items an integer.
- a NONE row (nothing found): at least 3 URLs listed in note that answered 200 to this cell, on at least 2 sites
  (2026-10-17 pilot: the local model cited guessed URLs that only gave connection errors), each a page below a site's
  root, not a search engine or encyclopedia (pilot: Poland "none found" citing google.com, wikipedia.org, archive.org,
  while Polish Humdrum scores exist).
- a DEFER row (local engine, night of 2026-10-17: it found nothing and claims nothing; the cell is searched again by
  another engine, data/sweep/build_funnel.py ignores it) is accepted as it is.
- the cell made at least as many probe calls as it wrote source rows.
- with --need-items (early-notation grid, data/sweep/find-early): every transcribed=yes row also needs items and items_url.
Prints nothing and exits 0 on accept; prints reasons otherwise.
usage: python data/sweep/find/check.py PART START ID [--need-items]
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).absolute().parents[3]   # not resolve(): data/ is a symlink since 11-06
HEADER = ["name", "url", "transcribed", "format", "access", "licence", "items", "items_url", "note"]
TRANSCRIBED = {"yes", "no", "unknown"}
GENERIC = ("google.", "bing.com", "duckduckgo.com", "wikipedia.org", "wikimedia.org", "yahoo.com")
ACCESS = {"download", "api", "iiif", "oai_pmh", "repo", "html_only", "on_request", "none"}


def norm(u: str) -> str:
    return u.strip().rstrip("/").removeprefix("https://").removeprefix("http://")


def main(part: str, start: str, cell: str, need_items: bool = False) -> list[str]:
    calls = [r for r in map(json.loads, open(ROOT / "data" / "polite" / "probe_log.jsonl"))
             if r.get("task") == cell and r["t"] >= start]
    ok = {norm(r["url"]) for r in calls if r.get("status") == 200} | {norm(r["final_url"]) for r in calls if r.get("status") == 200 and r.get("final_url")}
    lines = [l.rstrip("\n").split("\t") for l in open(part) if l.strip()]
    if not lines or lines[0] != HEADER:
        return [f"first line must be the header: {chr(9).join(HEADER)}"]
    rows, why = lines[1:], []
    if not rows:
        return ["no rows: write sources, or one NONE row"]
    for i, r in enumerate(rows, 2):
        if len(r) != len(HEADER) and r[0] == "DEFER":
            why.append(f"line {i}: the DEFER row has {len(r)} columns, need {len(HEADER)}: DEFER, then 7 empty columns (7 tabs), "
                       "then the note column listing the URLs you fetched with probe.py while searching, separated by ' ; '")
            continue
        if len(r) != len(HEADER):
            why.append(f"line {i}: {len(r)} columns, need {len(HEADER)}")
            continue
        d = dict(zip(HEADER, r))
        if d["name"] == "DEFER":   # 2026-10-17 night, local engine: "found nothing, search again later"; no claim to check
            continue
        if d["name"] == "NONE":
            urls = [u.strip() for u in d["note"].split(" ; ") if u.strip()]
            answered = [u for u in urls if norm(u) in ok and "/" in norm(u).strip("/")
                        and not any(g in norm(u).split("/")[0] for g in GENERIC)]
            hosts = {norm(u).split("/")[0] for u in answered}
            if len(answered) < 3 or len(hosts) < 2:
                why.append(f"line {i} NONE: needs >= 3 searched pages that answered 200 to this cell's probe.py, on >= 2 "
                           f"sites, each a catalogue or search page below the site root, not a search engine or Wikipedia (guessed URLs that fail do not count); answered: {answered[:5]}, not answered: "
                           f"{[u for u in urls if u not in answered][:5]}")
            continue
        if norm(d["url"]) not in ok:
            why.append(f"line {i}: url {d['url']!r} was not fetched with a 200 answer by this cell (ops/probe.py)")
        if d["transcribed"] not in TRANSCRIBED or d["access"] not in ACCESS:
            why.append(f"line {i}: transcribed must be one of {sorted(TRANSCRIBED)}, access one of {sorted(ACCESS)}")
        if need_items and d["transcribed"] == "yes" and not d["items"]:
            why.append(f"line {i}: a transcribed source needs items (how many transcribed scores/pages/files) and the items_url it was read on")
        if d["items"]:
            if not d["items"].isdigit():
                why.append(f"line {i}: items must be an integer or empty, got {d['items']!r}")
            elif norm(d["items_url"]) not in ok:
                why.append(f"line {i}: items_url {d['items_url']!r} was not fetched with a 200 answer by this cell")
    n_sources = sum(1 for r in rows if r and r[0] not in ("NONE", "DEFER"))
    if len(calls) < n_sources:
        why.append(f"{n_sources} source rows but only {len(calls)} probe calls by this cell")
    return why


if __name__ == "__main__":
    why = main(*sys.argv[1:4], need_items="--need-items" in sys.argv[4:])
    print("\n".join(why))
    sys.exit(1 if why else 0)
