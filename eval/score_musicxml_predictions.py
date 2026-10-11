"""Score a competitor's MusicXML outputs (data/runs/<model>/<eval_set>/<page_id>.musicxml) on a MusicXML eval set
with the frozen harness, sealed test tier. A missing page is scored as the worst page. One look per checkpoint.

usage: python eval/score_musicxml_predictions.py <model name> <eval_set> <checkpoint file>
"""
import json, sys
from pathlib import Path
sys.path.insert(0, ".")
from eval import harness
model, s, ck = sys.argv[1], sys.argv[2], sys.argv[3]
d = Path("data/runs") / model / s
pages = [r["page_id"] for r in harness.load_manifest(s, "test")]
preds = {p: (d / f"{p}.musicxml") if (d / f"{p}.musicxml").exists() else None for p in pages}
r = harness.score(model, s, "test", preds, checkpoint=ck)
print(json.dumps({k: r[k] for k in ("eval_set", "n_pages", "n_replaced_by_placeholder", "omr_ned", "ci95")}))
