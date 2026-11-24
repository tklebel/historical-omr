"""T178 residual look: which entries flag the clean OLiMPiC tuning lines under base and min11, and how many of those
are the same title (olimpic_work_meta.tsv composer+title) as the line. Prints counts; changes nothing."""
import json, csv, sys
from collections import Counter, defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops"))
import t178_measure as M
raw = json.loads((ROOT / "data/firewall/eval_grams.json").read_text())
ent = {k: {tuple(g) for g in v["grams"]} for k, v in raw.items()}
sizes = {k: len(v) for k, v in ent.items()}
index = defaultdict(list)
for k, v in ent.items():
    for g in v: index[g].append(k)
cal = {}
for l in (ROOT / "data/calibration/olimpic-scanned-calib/manifest.jsonl").read_text().splitlines():
    d = json.loads(l); cal[f"olimpic-scanned-calib/{d['page_id']}"] = d["source_filename"].split("/")[1]
meta = {r["score_id"]: (r["composer"], r["title"]) for r in csv.DictReader(open(ROOT / "data/firewall/olimpic_work_meta.tsv"), delimiter="\t")}
tun = [d["page_id"] for d in map(json.loads, (ROOT / "data/eval/olimpic-scanned/manifest.jsonl").read_text().splitlines()) if d["tier"] == "tuning"]
lines = [f"olimpic-scanned-calib/{p}" for p in tun if sizes[f"olimpic-scanned-calib/{p}"] >= 20]
for rule in ("base0.25", "min11"):
    flagged = same_title = other_set = 0
    kinds = Counter()
    for k in lines:
        h = M.hits(ent[k], index, sizes, lambda e: e == k or cal.get(e) == cal[k])
        es = [e for e, s in h.items() if M.fires(rule, s, len(ent[k]), sizes[e])]
        if not es: continue
        flagged += 1
        for e in es: kinds[e.split("/")[0]] += 1
        same_title += all(e in cal and meta.get(cal[e]) == meta.get(cal[k]) for e in es)
    print(rule, "flagged", flagged, "of", len(lines), "; all matching entries same composer+title:", same_title, "; matching entries by set:", dict(kinds))
