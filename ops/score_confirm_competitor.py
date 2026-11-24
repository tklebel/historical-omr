"""P3b/T190: ONE confirm-tier look for a competitor baseline (a baseline_* stage, listed in eval/confirm_stages.json). Refuses to start unless every page has been tried
by the runner (an output or a recorded failure row in runs.jsonl), because the look cannot be repeated for the same (set, checkpoint).
usage: python ops/score_confirm_competitor.py <model name> <dir with <page_id>.musicxml> <weights file> <stage>"""
import json
import sys
from pathlib import Path
sys.path.insert(0, ".")
from eval import harness
model, d, ck, stage = sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), sys.argv[4]
pages = [r["page_id"] for r in harness.load_manifest("olimpic-scanned", "confirm")]
tried = {json.loads(l).get("page") or json.loads(l).get("page_id") for l in open(d / "runs.jsonl")} if (d / "runs.jsonl").exists() else set()
untried = [p for p in pages if not (d / f"{p}.musicxml").exists() and p not in tried and not (d / "logs" / f"{p}.log").exists()]   # homr runner: logs/<page>.log marks a try
if untried:
    sys.exit(f"REFUSED: {len(untried)} of {len(pages)} pages neither have an output nor a recorded failure (first: {untried[:3]}); the confirm look is single-use")
preds = {p: (d / f"{p}.musicxml") if (d / f"{p}.musicxml").exists() else None for p in pages}
r = harness.score(model, "olimpic-scanned", "confirm", preds, checkpoint=ck, stage=stage)
print(json.dumps({k: r[k] for k in ("model", "eval_set", "tier", "n_pages", "n_replaced_by_placeholder", "omr_ned", "ci95", "harness_hash")}))
