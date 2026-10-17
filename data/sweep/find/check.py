"""pi-grid check for the source-search grid (data/sweep/find): accept a cell's TSV only if every claim is in
data/polite/probe_log.jsonl under this cell (task == GRID_TASK == cell id) since the attempt began.
- each source row: its url was fetched by this cell with status 200; items needs an items_url fetched 200 by this cell;
  transcribed/access in their word lists; items an integer.
- a NONE row (nothing found): at least 3 URLs listed in note, each fetched by this cell (any answer, refusals count).
- the cell made at least as many probe calls as it wrote source rows.
Prints nothing and exits 0 on accept; prints reasons otherwise.
usage: python data/sweep/find/check.py PART START ID
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HEADER = ["name", "url", "transcribed", "format", "access", "licence", "items", "items_url", "note"]
TRANSCRIBED = {"yes", "no", "unknown"}
ACCESS = {"download", "api", "iiif", "oai_pmh", "repo", "html_only", "on_request", "none"}


def norm(u: str) -> str:
    return u.strip().rstrip("/").removeprefix("https://").removeprefix("http://")


def main(part: str, start: str, cell: str) -> list[str]:
    calls = [r for r in map(json.loads, open(ROOT / "data" / "polite" / "probe_log.jsonl"))
             if r.get("task") == cell and r["t"] >= start]
    ok = {norm(r["url"]) for r in calls if r.get("status") == 200} | {norm(r["final_url"]) for r in calls if r.get("status") == 200 and r.get("final_url")}
    any_call = {norm(r["url"]) for r in calls}
    lines = [l.rstrip("\n").split("\t") for l in open(part) if l.strip()]
    if not lines or lines[0] != HEADER:
        return [f"first line must be the header: {chr(9).join(HEADER)}"]
    rows, why = lines[1:], []
    if not rows:
        return ["no rows: write sources, or one NONE row"]
    for i, r in enumerate(rows, 2):
        if len(r) != len(HEADER):
            why.append(f"line {i}: {len(r)} columns, need {len(HEADER)}")
            continue
        d = dict(zip(HEADER, r))
        if d["name"] == "NONE":
            urls = [u for u in d["note"].split(" ; ") if u.strip()]
            missing = [u for u in urls if norm(u) not in any_call]
            if len(urls) < 3 or missing:
                why.append(f"line {i} NONE: needs >= 3 searched URLs fetched by this cell; listed {len(urls)}, not in the fetch log: {missing[:5]}")
            continue
        if norm(d["url"]) not in ok:
            why.append(f"line {i}: url {d['url']!r} was not fetched with a 200 answer by this cell (ops/probe.py)")
        if d["transcribed"] not in TRANSCRIBED or d["access"] not in ACCESS:
            why.append(f"line {i}: transcribed must be one of {sorted(TRANSCRIBED)}, access one of {sorted(ACCESS)}")
        if d["items"]:
            if not d["items"].isdigit():
                why.append(f"line {i}: items must be an integer or empty, got {d['items']!r}")
            elif norm(d["items_url"]) not in ok:
                why.append(f"line {i}: items_url {d['items_url']!r} was not fetched with a 200 answer by this cell")
    n_sources = sum(1 for r in rows if r and r[0] != "NONE")
    if len(calls) < n_sources:
        why.append(f"{n_sources} source rows but only {len(calls)} probe calls by this cell")
    return why


if __name__ == "__main__":
    why = main(*sys.argv[1:4])
    print("\n".join(why))
    sys.exit(1 if why else 0)
