"""Issue 4: score Transcoda's raw **kern predictions on the Polish scans with the frozen harness (eval/harness.py).

Two scorings of the same predictions: GT = transcription_kern (predictions scored as kern), and
GT = transcription_xml (predictions converted kern -> MusicXML with the same hum2xml Transcoda uses; a failed
conversion is a missing prediction, i.e. NED 1 for that page). Eval sets are tuning-tier, so no look is consumed.

usage: python eval/run_issue4.py <raw_predictions.jsonl> <polish dataset dir (save_to_disk arrow files)> <hum2xml> <model name>
"""
import json
import subprocess
import sys
from pathlib import Path

import pyarrow as pa

from eval import harness

# Transcoda's own header/terminator completion (pure python), so raw kern becomes a parseable Humdrum document
sys.path.insert(0, str(harness.DATA / "raw" / "git" / "transcoda"))
from src.benchmark.conversion import ensure_humdrum_document  # noqa: E402

preds_file, dataset_dir, hum2xml, model = sys.argv[1:5]
ds = pa.ipc.open_stream(Path(dataset_dir) / 'data-00000-of-00001.arrow').read_all().select(['transcription', 'transcription_xml']).to_pylist()
rows = [json.loads(l) for l in Path(preds_file).read_text().splitlines() if l]
assert len(rows) == len(ds), (len(rows), len(ds))
assert [r["sample_index"] for r in rows] == list(range(len(ds)))
print("harness_hash", harness.harness_hash(), "pages", len(ds))


def kern_to_xml(kern: str, out: Path) -> Path | None:
    tmp = out.with_suffix(".krn.tmp")
    tmp.write_text(ensure_humdrum_document(kern))
    r = subprocess.run([hum2xml, str(tmp)], capture_output=True, text=True)
    tmp.unlink()
    if r.returncode != 0 or not r.stdout.strip():
        return None
    out.write_text(r.stdout)
    return out


for gt_col, suffix in (("transcription", ".krn"), ("transcription_xml", ".musicxml")):
    name = f"issue4_polish_gt_{gt_col}"
    root = harness.DATA / "eval" / name
    (root / "gt").mkdir(parents=True, exist_ok=True)
    (root / "pred").mkdir(exist_ok=True)
    manifest, predictions = [], {}
    for i, (row, pred_row) in enumerate(zip(ds, rows)):
        gt = root / "gt" / f"p{i:03d}{suffix}"
        gt.write_text(ensure_humdrum_document(row[gt_col]) if suffix == '.krn' else row[gt_col])
        manifest.append({"page_id": f"p{i:03d}", "gt": str(gt), "archive": "polish", "tier": "tuning"})
        pred = root / "pred" / f"p{i:03d}{suffix}"
        if suffix == ".krn":
            pred.write_text(ensure_humdrum_document(pred_row["prediction"]))
            predictions[f"p{i:03d}"] = pred
        else:
            predictions[f"p{i:03d}"] = kern_to_xml(pred_row["prediction"], pred)
    (root / "manifest.jsonl").write_text("\n".join(json.dumps(m) for m in manifest) + "\n")
    result = harness.score(model, name, "tuning", predictions)
    print(json.dumps({k: result[k] for k in ("eval_set", "n_pages", "n_replaced_by_placeholder", "harness_hash",
                                             "omr_ned", "ci95", "per_archive")}))
