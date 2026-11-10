"""Top-100 melody candidates: pairs (pool score, eval work) from out/melody_hits.tsv ranked by c8 * f8 (shared 8-runs times their containment), the best eval work per pool score, with PDMX evidence; writes out/melody_top100.tsv."""
import csv, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
for p in (ROOT, ROOT / "ops", ROOT / "train", ROOT / "ops/arrangement_probe"): sys.path.insert(0, str(p))
from find_versions import read_pool
meta = {r["mxl"].lstrip("./"): r for r in read_pool()[0]}
hits = list(csv.DictReader(open(OUT / "melody_hits.tsv"), delimiter="\t"))
for h in hits:
    h["rank"] = int(h["c8"]) * float(h["f8"])
hits.sort(key=lambda h: -h["rank"])
best = {}
for h in hits:
    best.setdefault(h["mxl"], h)
hits = list(best.values())   # best eval work per pool score
with open(OUT / "melody_top100.tsv", "w", newline="") as f:
    w = csv.writer(f, delimiter="\t")
    w.writerow(["n", "mxl", "eval_work", "c6", "c8", "n6_score", "n6_work", "f", "n8_score", "n8_work", "f8", "pdmx_title", "pdmx_composer", "pdmx_artist", "bars", "notes", "dedup"])
    for i, h in enumerate(hits[:100], 1):
        m = meta[h["mxl"]]
        w.writerow([i, h["mxl"], h["eval_work"] if "eval_work" in h else h["work"], h["c6"], h["c8"], h["n6_score"], h["n6_work"], h["f"], h["n8_score"], h["n8_work"], h["f8"], m["title"], m["composer_name"], m["artist_name"], m["song_length.bars"], m["n_notes"], m["subset:deduplicated"]])
print(len(hits), "pairs;", len({h['mxl'] for h in hits[:100]}), "scores and", len({h['work'] for h in hits[:100]}), "works in the top 100")
