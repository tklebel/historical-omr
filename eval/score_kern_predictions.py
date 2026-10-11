"""Score a competitor's raw **kern predictions (Transcoda's raw_predictions.jsonl format: sample_index, prediction)
on a kern eval set with the frozen harness. Each prediction is completed into a Humdrum document with Transcoda's
end-aware helper, exactly as the ground truth was; nothing else is changed. Page id = p<sample_index:03d>.

A sealed tier (test/confirm) is one look per checkpoint: the harness refuses a second.

usage: python eval/score_kern_predictions.py <raw_predictions.jsonl | dir of <page_id>.krn> <eval_set> <tier> <model name> <checkpoint file>
  (a directory holds already-converted kern, e.g. from eval/convert_musicxml.py; used as-is, a missing page is empty)
  -> data/runs/<model>/<eval_set>/pred/*.krn, data/eval/results/<model>/<eval_set>.<tier>.json
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval import harness  # noqa: E402

sys.path.insert(0, str(harness.DATA / "raw" / "git" / "transcoda"))
from src.benchmark.conversion import ensure_humdrum_document  # noqa: E402

preds, eval_set, tier, model, checkpoint = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5]
out = harness.DATA / "runs" / model / eval_set / "pred"
predictions = {}
if preds.is_dir():
    pages = [r["page_id"] for r in harness.load_manifest(eval_set, tier)]
    predictions = {pid: (preds / f"{pid}.krn") if (preds / f"{pid}.krn").exists() else None for pid in pages}
else:
    out.mkdir(parents=True, exist_ok=True)
for row in ([] if preds.is_dir() else (json.loads(l) for l in preds.read_text().splitlines() if l.strip())):
    assert row["raw_format"] == "kern", row["raw_format"]
    page = f"p{row['sample_index']:03d}"
    if row["prediction"].strip():
        (out / f"{page}.krn").write_text(ensure_humdrum_document(row["prediction"]))
        predictions[page] = out / f"{page}.krn"
    else:
        predictions[page] = None   # empty output: scored as the worst page
result = harness.score(model, eval_set, tier, predictions, checkpoint=checkpoint)
print(json.dumps({k: result[k] for k in ("model", "eval_set", "tier", "n_pages", "n_replaced_by_placeholder",
                                         "harness_hash", "gt_hash", "omr_ned", "ci95")}))
