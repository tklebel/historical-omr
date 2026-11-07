"""pi-grid check for the competitors table: every row's count_url and licence_url must have been fetched with 200 by this cell
(data/polite/probe_log.jsonl, task == cell id, since the attempt start); count an integer; quote non-empty. Prints reasons, nothing on accept."""
import json, sys
from pathlib import Path
ROOT = Path(__file__).absolute().parents[3]   # not resolve(): data/ is a symlink since 11-06
HEADER = ["dataset", "column", "count", "unit", "licence", "year", "count_url", "count_quote", "note"]
COLUMNS = {"omr_pairs", "symbolic", "scans_only", "midi"}
norm = lambda u: u.strip().rstrip("/").removeprefix("https://").removeprefix("http://")
part, start, cell = sys.argv[1:4]
calls = [r for r in map(json.loads, open(ROOT / "data/polite/probe_log.jsonl")) if r.get("task") == cell and r["t"] >= start and r.get("status") == 200]
nomusic = {norm(r["url"]) for r in calls if r.get("music_terms") == 0} | {norm(r["final_url"]) for r in calls if r.get("final_url") and r.get("music_terms") == 0}
ok = {norm(r["url"]) for r in calls} | {norm(r["final_url"]) for r in calls if r.get("final_url")}
lines = [l.rstrip("\n").split("\t") for l in open(part) if l.strip()]
why = []
if not lines or lines[0] != HEADER:
    why.append("first line must be the header: " + "\t".join(HEADER))
else:
    if len(lines) < 2:
        why.append("no rows")
    for i, r in enumerate(lines[1:], 2):
        if len(r) != len(HEADER):
            why.append(f"line {i}: {len(r)} columns, need {len(HEADER)}"); continue
        d = dict(zip(HEADER, r))
        if d["column"] not in COLUMNS: why.append(f"line {i}: column must be one of {sorted(COLUMNS)}")
        if not d["count"].isdigit(): why.append(f"line {i}: count must be an integer (pages for scans, scores for symbolic, page+transcription pairs for omr_pairs, files for midi)")
        if norm(d["count_url"]) not in ok: why.append(f"line {i}: count_url {d['count_url']!r} was not fetched with 200 by this cell")
        if norm(d["count_url"]) in nomusic: why.append(f"line {i}: count_url {d['count_url']!r} was fetched but the page has no music term (music, midi, score, notation...): is it a music dataset?")
        if len(d["count_quote"]) < 10: why.append(f"line {i}: count_quote must be the sentence or table cell copied from count_url that states the count")
        if not d["year"].isdigit(): why.append(f"line {i}: year must be a 4-digit year")
print("\n".join(why)); sys.exit(1 if why else 0)
