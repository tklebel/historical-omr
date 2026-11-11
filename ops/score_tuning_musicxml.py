"""Score a competitor's MusicXML outputs on OLiMPiC scanned TUNING-dev with the frozen harness (appends one candidate row to data/eval/tuning_ledger.jsonl; k grows, D-2026-11-11-k).
Missing page = scored as the worst page by the harness. No sealed tier is touched.
usage: python ops/score_tuning_musicxml.py <model name> <dir with <page_id>.musicxml>"""
import json
import sys
from pathlib import Path
sys.path.insert(0, ".")
from eval import harness
model, d = sys.argv[1], Path(sys.argv[2])
pages = [r["page_id"] for r in harness.load_manifest("olimpic-scanned", "tuning")]
preds = {p: (d / f"{p}.musicxml") if (d / f"{p}.musicxml").exists() else None for p in pages}
r = harness.score(model, "olimpic-scanned", "tuning", preds)
print(json.dumps({k: r[k] for k in ("model", "eval_set", "tier", "n_pages", "n_replaced_by_placeholder", "omr_ned", "ci95", "harness_hash")}))
