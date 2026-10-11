"""Turn btrkeks/polish-scores (112 historical Polish scan pages, kern + MusicXML; Transcoda paper, arXiv 2605.10835)
into a harness eval set: data/eval/polish-scores/{images,gt}/ + manifest.jsonl. Ground truth is the MusicXML column.

Every page goes to tier "test" (sealed), decision 2026-10-11 (STATE.md): the set is one unsplit table released
"evaluation only", with published competitor numbers, and it covers nearly all of upstream PRAIG/polish-scores
(train 83 + val 10 + test 24 = 117 pages), so no disjoint Polish pages exist for tuning or confirmation.

Writes into a temp folder and renames it into place; refuses to overwrite an existing set.

usage: python eval/ingest_polish.py <parquet>
"""
import hashlib
import io
import json
import shutil
import sys
from pathlib import Path

import pyarrow.parquet as pq
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval import harness  # noqa: E402

parquet, eval_set = Path(sys.argv[1]), "polish-scores"
final = harness.DATA / "eval" / eval_set
if final.exists():
    sys.exit(f"{final} exists; refusing to overwrite an eval set")
tmp = final.with_name(final.name + ".partial")
shutil.rmtree(tmp, ignore_errors=True)
(tmp / "images").mkdir(parents=True)
(tmp / "gt").mkdir()

manifest = []
for i, r in enumerate(pq.read_table(parquet, columns=["image", "transcription_xml"]).to_pylist()):
    img = r["image"]["bytes"]
    fmt = Image.open(io.BytesIO(img)).format.lower()
    Image.open(io.BytesIO(img)).load()   # fails loudly on an undecodable image
    page_id = f"p{i:03d}"
    image = tmp / "images" / f"{page_id}.{'jpg' if fmt == 'jpeg' else fmt}"
    image.write_bytes(img)
    (tmp / "gt" / f"{page_id}.musicxml").write_text(r["transcription_xml"])
    manifest.append({"page_id": page_id, "archive": "polish", "tier": "test",
                     "gt": str(final / "gt" / f"{page_id}.musicxml"), "image": str(final / "images" / image.name),
                     "image_sha256": hashlib.sha256(img).hexdigest(), "source": f"{parquet} row {i}"})
(tmp / "manifest.jsonl").write_text("".join(json.dumps(m) + "\n" for m in manifest))
tmp.rename(final)
print(eval_set, len(manifest), "pages")
