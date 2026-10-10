import os, sys, json, tempfile, importlib
from pathlib import Path
T = sys.argv[1]; sys.path.insert(0, T)
import music21 as m21
tmp = Path(tempfile.mkdtemp()); os.environ["OMR_DATA"] = str(tmp)
import eval.harness as hm
d = tmp / "eval" / "toy"; d.mkdir(parents=True)
empty_mx = '<?xml version="1.0"?><score-partwise version="4.0"><part-list><score-part id="P1"><part-name>x</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes><divisions>1</divisions></attributes></measure></part></score-partwise>'
rows=[]
for i, w in enumerate(["bach/bwv66.6"]):
    s = m21.converter.parse(m21.corpus.getWork(w)); gt = d / f"g{i}.musicxml"; s.write("musicxml", fp=str(gt))
    rows.append({"page_id": "real", "gt": str(gt), "archive": "A", "tier": "tuning"})
for i in range(5):
    p = d / f"e{i}.musicxml"; p.write_text(empty_mx.replace('number="1"', f'number="{i+1}"')); rows.append({"page_id": f"empty{i}", "gt": str(p), "archive": "B", "tier": "tuning"})
(d / "manifest.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
r = hm.score("m", "toy", "tuning", {"real": Path(rows[0]["gt"])})
print({p["page_id"]: (p["ed"], p["numsyms"], p["gt_numsyms"]) for p in r["pages"]}, "per_archive", r["per_archive"], "headline", r["headline_worst_archive"], "omr_ned", r["omr_ned"])
