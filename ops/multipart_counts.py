"""Count the PDMX scores a multi-part (2+ tracks) line set could be rendered from, with the filters of ops/render_lines.select_scores.
usage: python ops/multipart_counts.py > data/reports/multipart/pdmx_counts.json   (needs the project venv; reads PDMX.csv only)"""
import collections, csv, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT))
import render_lines as rl
from firewall.keys import work_keys
ev = rl.eval_keys()
c = collections.defaultdict(collections.Counter)
for r in csv.DictReader(open(rl.PDMX / "PDMX.csv", newline="")):
    k = r["n_tracks"] if r["n_tracks"] in ("1", "2", "3", "4", "5", "6") else "7+"
    c[k]["all"] += 1
    if r["license_conflict"] != "False" or r["subset:all_valid"] != "True":
        continue
    c[k]["valid_license_ok"] += 1
    if r["subset:deduplicated"] != "True":
        continue
    c[k]["deduplicated"] += 1
    wk = set()
    for t in {r["title"], r["song_name"]} - {"", "NA"}:
        wk |= work_keys({"composer": r["composer_name"] or r["artist_name"], "title": t})
    if wk & ev:
        c[k]["eval_work"] += 1
        continue
    c[k]["selectable"] += 1
    bars = float(r["song_length.bars"] or 0)
    c[k]["bars_sum"] += int(bars)
    c[k]["has_lyrics"] += r["has_lyrics"] == "True"
    c[k]["bars_lt_800"] += bars < 800
print(json.dumps({k: dict(v) for k, v in sorted(c.items())}, indent=1))
