"""Score a competitor's MusicXML outputs on any eval set tier (default tuning) with the frozen harness. Missing page = harness placeholder.
usage: python ops/score_set_musicxml.py <model name> <eval set> <dir with <page_id>.musicxml> [tier]"""
import json
import sys
from pathlib import Path
sys.path.insert(0, ".")
from eval import harness
model, eval_set, d = sys.argv[1], sys.argv[2], Path(sys.argv[3])
tier = sys.argv[4] if len(sys.argv) > 4 else "tuning"
pages = [r["page_id"] for r in harness.load_manifest(eval_set, tier)]
preds = {p: (d / f"{p}.musicxml") if (d / f"{p}.musicxml").exists() and (d / f"{p}.musicxml").stat().st_size else None for p in pages}
r = harness.score(model, eval_set, tier, preds)
print(json.dumps({k: r[k] for k in ("model", "eval_set", "tier", "n_pages", "n_replaced_by_placeholder", "omr_ned", "ci95", "harness_hash")}))
