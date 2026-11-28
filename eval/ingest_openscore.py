"""Turn the guangyangmusic OpenScore eval parquet (Lieder 64, String Quartets 252; LEGATO paper Table 1) into a
harness eval set: data/eval/<set>/{images,gt}/ + manifest.jsonl.

Camera pages only (column image_imslp, the IMSLP scan). The rendered column (image_mscore) shares its ground truth
with the camera page, so it cannot be a second set in another tier; it is not ingested.

Every page goes to tier "test" (sealed): these are the public sets with published competitor numbers, so we never
select on them. Our tuning and confirmation pages come from other sets (decision 2026-10-10, STATE.md).

Writes into a temp folder and renames it into place, so a crash leaves no half set; refuses to overwrite an
existing set.

usage: python eval/ingest_openscore.py <parquet> <eval_set name>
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

# pages whose notes repeat another page of the same score, each checked by eye (diff of the two MusicXML files:
# only the credit page number and the measure numbers differ). Keyed by source filename.
REPEATS = {"IMSLP16883-Satie_Je-te-Veux 6": "IMSLP16883-Satie_Je-te-Veux 4"}   # refrain, checked 2026-10-10

parquet, eval_set = Path(sys.argv[1]), sys.argv[2]
final = (harness.DATA / "eval" / eval_set).resolve()   # shared-folder path in manifests (2026-11-28)
if final.exists():
    sys.exit(f"{final} exists; refusing to overwrite an eval set")
tmp = final.with_name(final.name + ".partial")
shutil.rmtree(tmp, ignore_errors=True)
(tmp / "images").mkdir(parents=True)
(tmp / "gt").mkdir()

rows = pq.read_table(parquet, columns=["image_imslp", "musicxml", "filename"]).to_pylist()
manifest = []
for i, r in enumerate(rows):
    img = r["image_imslp"]["bytes"]
    fmt = Image.open(io.BytesIO(img)).format.lower()   # also fails loudly on an undecodable image
    Image.open(io.BytesIO(img)).load()
    page_id = f"p{i:03d}"
    image = tmp / "images" / f"{page_id}.{'jpg' if fmt == 'jpeg' else fmt}"
    image.write_bytes(img)
    gt = tmp / "gt" / f"{page_id}.musicxml"
    gt.write_text(r["musicxml"])
    manifest.append({"page_id": page_id, "source_filename": r["filename"], "archive": "imslp", "tier": "test",
                     "gt": str(final / "gt" / gt.name), "image": str(final / "images" / image.name),
                     "image_sha256": hashlib.sha256(img).hexdigest(),
                     "source": f"{parquet} row {i}"})
by_filename = {m["source_filename"]: m["page_id"] for m in manifest}
for m in manifest:
    if m["source_filename"] in REPEATS:
        m["same_music_as"] = by_filename[REPEATS[m["source_filename"]]]
(tmp / "manifest.jsonl").write_text("".join(json.dumps(m) + "\n" for m in manifest))
tmp.rename(final)
print(eval_set, len(manifest), "pages")
