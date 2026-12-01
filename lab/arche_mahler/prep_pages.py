"""All TIFFs under <src> (one folder per set) -> PNG pages + manifest.jsonl with absolute paths. page_id = file stem."""
import json, sys
from pathlib import Path
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
src, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
(out / "pages").mkdir(parents=True, exist_ok=True); rows = []
for f in sorted(src.rglob("*.tif")):
    im = Image.open(f); p = out / "pages" / f"{f.stem}.png"
    if not p.exists(): im.convert("RGB").save(p)
    rows.append({"page_id": f.stem, "image": str(p), "set": f.parent.name, "size": im.size}); print(f.parent.name, f.stem, im.mode, im.size, flush=True)
(out / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
