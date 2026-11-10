"""Round 2 copy of render_versions.py (verified versions of versions_hand_r2.tsv, scratch set arrangement-leak-probe-r2); probe step 3a: render the hand-verified versions (out/versions_hand_r2.tsv, verdict 'version') with the builder's own process_score (ops/render_lines.py imported, not changed),
both renderers, note threshold 29 and cap 8 as the 32k build; rows go to data/datasets/arrangement-leak-probe/train.jsonl (ids "<renderer>/<cid>/sN"), a scratch set.
Planted lines are added by plant.py."""
import csv, json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
os.environ["RENDER_RAW"] = str(OUT / "raw")
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT / "train"))
import render_lines as RL
SET = ROOT / "data/datasets/arrangement-leak-probe-r2"
rows_v = [r for r in csv.DictReader(open(OUT / "versions_hand_r2.tsv"), delimiter="\t") if r["verdict"] == "version"]
RL.extract([{"mxl": r["mxl"]} for r in rows_v])
procs, names = RL.start_displays(1)
res, counts = [], {}
try:
    for r in rows_v:
        xml = RL.read_mxl(RL.RAW / r["mxl"])
        cid = Path(r["mxl"]).stem
        for ren in ("musescore", "verovio"):
            rows, c, _ = RL.process_score(xml, cid, ren, 29, SET, names[0])
            for x in rows: x["work"] = r["work"]
            res += rows
            counts[f"{r['work']}|{cid[-6:]}|{ren}"] = {"lines": len(rows), **{k: v for k, v in c.items() if k.startswith(("dropped", "failed", "systems_total"))}}
finally:
    for p in procs: p.terminate()
with open(SET / "versions_lines.jsonl", "w") as f:
    for x in res: f.write(json.dumps(x, ensure_ascii=False) + "\n")
print(json.dumps(counts, indent=0)[:1800]); print(len(res), "lines")
