"""Convert a run's tuning predictions with upstream train/predict_smt.convert_lines(), unchanged, taking the page ids
from data/eval/olimpic-scanned/manifest.jsonl directly. Skips only harness.load_manifest()'s check of the OTHER eval
manifests, which fails while data/eval/smb-dev2/manifest.jsonl points at missing files (2026-11-30 19:18Z).
Run from the repo root: python <this> <run dir>"""
import json, sys
from pathlib import Path
sys.path.insert(0, "."); sys.path.insert(0, "train")
import predict_smt as P
run = Path(sys.argv[1])
rows = [r for r in map(json.loads, open("data/eval/olimpic-scanned/manifest.jsonl")) if r["tier"] == "tuning"]
preds = {json.loads(l)["page_id"]: json.loads(l) for l in (run / "pred" / "olimpic-scanned.tuning.jsonl").read_text().splitlines()}
assert len(preds) == len(rows) == 1396, (len(preds), len(rows))
xml = run / "pred" / "olimpic-scanned.tuning"; xml.mkdir(exist_ok=True)
how = P.convert_lines(P.run_target(run), {r["page_id"]: preds[r["page_id"]]["lmx"] for r in rows}, xml)
print(f"converted {sum(1 for p in how if (xml / f'{p}.musicxml').exists())} of {len(rows)} lines to MusicXML in {xml}")
