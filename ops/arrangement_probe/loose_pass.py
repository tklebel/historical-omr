"""Loose composer+title pass for hand review: composer surname in PDMX composer/artist/title AND (shared distinctive word or ratio >= 0.5). Writes out/loose.tsv."""
import csv, sys, re, difflib
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "ops/arrangement_probe"))
from find_versions import eval_work_list, PDMX, _fold, surname, bare, distinctive, read_pool, OUT
works = eval_work_list()
rows, _ = read_pool()
out = set()
for w in works:
    sn = surname(w["composer"])
    if not sn: continue
    for r in rows:
        txt = " ".join([r["composer_name"], r["artist_name"], r["title"]])
        if sn not in set(re.findall(r"[a-z]+", _fold(txt))): continue
        pt = bare(re.split(r"\s+-\s+", r["title"])[0] + " " + r["song_name"])
        for et in w["titles"]:
            ed = distinctive(et)
            if (ed & set(pt.split())) or difflib.SequenceMatcher(None, bare(et), pt).ratio() >= 0.5:
                out.add((w["id"], et, r["title"], r["song_name"], r["composer_name"], r["song_length.bars"], r["n_notes"], r["wk_excluded"], r["mxl"].lstrip("./")))
with open(OUT / "loose.tsv", "w") as f:
    for o in sorted(out): f.write("\t".join(map(str, o)) + "\n")
print(len(out))
