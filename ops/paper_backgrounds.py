"""Cut real paper textures from blank page margins of open-licence BSB pool scans (T194).

200 pages (seed 0) from bsb_mdz rows whose rights are Public Domain Mark; per page, per side, the largest ink-free
rectangle that touches the border (inset 2% so scan edges and shadows stay out). Up to 500 patches ->
data/paper_bg/<sha8>_<side>.png + data/paper_bg/manifest.jsonl {sha, library, item_id, page_index, side, box, file}.
Idempotent: a patch that exists is not rewritten. usage: python ops/paper_backgrounds.py [--pages 200] [--max 500]
"""
import argparse
import json
import random
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ingest.store import path_for  # noqa: E402

MIN_SIDE = 80          # px, both sides of the patch
INK_FRAC = 0.70        # a pixel darker than this share of the paper level counts as ink
INSET = 0.02           # share of the page size skipped at every edge
MIN_STD, MAX_MEAN = 1.5, 250   # flat white (scan outside the sheet, or a cleaned page) carries no texture
MAX_DARK_EDGE = 0.6    # a patch whose mean is below this share of the paper level is a shadow, not paper


def longest_run(ok):
    best, start, cur = (0, 0), None, 0
    for i, v in enumerate(list(ok) + [False]):
        if v and start is None:
            start = i
        if not v and start is not None:
            if i - start > best[1] - best[0]:
                best = (start, i)
            start = None
    return best


def side_rect(ink, side):
    """Largest ink-free rectangle touching `side` ('left','right','top','bottom') inside the inset page."""
    if side in ("top", "bottom"):
        r = side_rect(ink.T, "left" if side == "top" else "right")
        return None if r is None else (r[1], r[0], r[3], r[2])
    h, w = ink.shape
    i = int(INSET * min(h, w))
    best, area = None, 0
    for k in range(MIN_SIDE, w // 2, 8):
        x0, x1 = (i, i + k) if side == "left" else (w - i - k, w - i)
        rows = ink[:, x0:x1].any(1)
        rows[:i] = True
        rows[h - i:] = True
        a, b = longest_run(~rows)
        if b - a >= MIN_SIDE and k * (b - a) > area:
            best, area = (x0, a, x1, b), k * (b - a)
    return best


def patches(img):
    g = np.asarray(img, np.float32)
    paper = np.percentile(g, 90)
    ink = g < INK_FRAC * paper
    for side in ("left", "right", "top", "bottom"):
        box = side_rect(ink, side)
        if box is None:
            continue
        x0, y0, x1, y1 = box
        cut = g[y0:y1, x0:x1]
        if cut.mean() < MAX_DARK_EDGE * paper or cut.mean() >= MAX_MEAN or cut.std() < MIN_STD:
            continue
        yield side, box


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pages", type=int, default=200)
    ap.add_argument("--max", type=int, default=500)
    a = ap.parse_args()
    out = ROOT / "data" / "paper_bg"
    out.mkdir(parents=True, exist_ok=True)
    rows = [json.loads(l) for l in open(ROOT / "data/pools/scans.jsonl")]
    rows = [r for r in rows if r["library"] == "bsb_mdz" and "publicdomain" in r["rights"]]
    random.Random(0).shuffle(rows)
    manifest = []
    for r in rows[:a.pages]:
        img = Image.open(path_for(r["sha"])).convert("L")
        for side, box in patches(img):
            f = out / f"{r['sha'][:8]}_{side}.png"
            if not f.exists():
                img.crop(box).save(f)
            manifest.append({"sha": r["sha"], "library": r["library"], "item_id": r["item_id"], "page_index": r["page_index"],
                             "side": side, "box": list(box), "file": f.name, "rights": r["rights"]})
    manifest = manifest[:a.max]
    tmp = out / "manifest.jsonl.tmp"
    tmp.write_text("".join(json.dumps(m) + "\n" for m in manifest))
    tmp.replace(out / "manifest.jsonl")
    print(f"{len(manifest)} patches from {len({m['sha'] for m in manifest})} of {a.pages} pages")


if __name__ == "__main__":
    main()
