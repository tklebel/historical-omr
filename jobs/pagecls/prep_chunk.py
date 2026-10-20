"""Cut the next chunk of fetched, not yet chunked pages: downscale to <=1M pixels (what the labeller sees anyway) and write
data/pagecls/chunks/<chunk>/{img/,manifest.jsonl}. Manifest image paths are the Linz paths (REMOTE/<chunk>/img/...).
usage: prep_chunk.py <chunk id> <n pages> <internet_archive|bsb_mdz>
Pages whose file name is in an earlier chunk's manifest are skipped; the pick is the first n files in name order."""
import json, sys
from pathlib import Path
from PIL import Image
from concurrent.futures import ProcessPoolExecutor

R = Path(__file__).resolve().parent.parent.parent
REMOTE = "/data/fs201045/rl41113/pagecls/chunks"
MAX_PIXELS = 1_000_000


def shrink(args):
    src, dst = args
    im = Image.open(src).convert("RGB")
    k = (MAX_PIXELS / (im.width * im.height)) ** 0.5
    if k < 1:
        im = im.resize((int(im.width * k), int(im.height * k)), Image.LANCZOS)
    im.save(dst, quality=85)


if __name__ == "__main__":
    chunk, n, lib = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    out = R / "data/pagecls/chunks" / chunk
    assert not out.exists(), f"{out} exists"
    taken = set()
    for m in (R / "data/pagecls/chunks").glob("*/manifest.jsonl"):
        taken |= {Path(json.loads(l)["src"]).name for l in open(m)}
    files = [f for f in sorted((R / "data/pagecls/img" / lib).glob("*.jpg")) if f.name not in taken][:n]
    assert files, "nothing to chunk"
    tmp = out.with_name(out.name + ".partial")
    (tmp / "img").mkdir(parents=True)
    jobs = [(f, tmp / "img" / f.name) for f in files]
    with ProcessPoolExecutor(4) as ex:
        list(ex.map(shrink, jobs, chunksize=50))
    rows = [{"item": f.stem.replace("_", "#", 1) if lib == "bsb_mdz" else f.stem, "library": lib, "src": str(f),
             "image": f"{REMOTE}/{chunk}/img/{f.name}"} for f in files]
    (tmp / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
    tmp.rename(out)
    print(len(rows), "pages in", out)
