"""Scan-style degradation of a training line (stage 1c, issue #33). Image only, never the target.

mode "page": paper tone and stains, uneven ink, ink bleed, blur, JPEG, small rotation, neighbour-system ink clipped at the top and bottom.
mode "page+text": the same, then printed words in the free rows above and below the music (never on it, never on each other). Ranges are in docs/CONSTANTS.md (degrade.AGE_RANGES).
"""
import io

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

AGE_RANGES = {
    "paper_grey": (0.78, 1.0),        # background level, 1.0 = white
    "stain": (0.0, 0.15),             # strength of low-frequency darkening
    "ink_unevenness": (0.0, 0.5),     # share of ink lost by smooth noise
    "bleed_frac": (0.0, 0.004),       # blur of the ink mask, as a fraction of image height
    "blur_frac": (0.0, 0.006),        # blur of the whole page, fraction of height
    "jpeg_quality": (35, 90),
    "rotation_deg": (-1.0, 1.0),
    "neighbour_ink_prob": (0.0, 1.0),  # drawn, then compared with a coin; strip height below
    "neighbour_frac": (0.03, 0.12),   # strip height, fraction of height
}
_MEASURE = ImageDraw.Draw(Image.new("L", (1, 1)))
WORDS = ["Allegro", "p", "mf", "cresc.", "dolce", "Lie-be", "und", "Herz", "ritard.", "Andante", "sempre", "Ped.", "la", "Gott"]


def draw_params(rng):
    return {k: float(rng.uniform(lo, hi)) for k, (lo, hi) in AGE_RANGES.items()}


def _smooth_noise(rng, h, w, cell):
    small = rng.random((max(2, h // cell + 2), max(2, w // cell + 2))).astype(np.float32)
    return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255


def place_words(h, w, content_top, content_bot, rng, edge=0):
    """(x0, y0, x1, y1, size, word) boxes in the free rows above and below the music (rows content_top..content_bot hold ink); none overlap."""
    boxes = []
    for y_lo, y_hi in ((edge, content_top - 2), (content_bot + 3, h - edge)):
        room = y_hi - y_lo
        size = min(int(h * 0.09), int(room * 0.8))
        if size < 8:
            continue
        font = ImageFont.load_default(size=size)
        for _ in range(int(rng.integers(1, 4))):
            word = str(rng.choice(WORDS))
            x0b, y0b, x1b, y1b = _MEASURE.textbbox((0, 0), word, font=font, anchor="lt")
            ww, hh = x1b - x0b, y1b - y0b
            if ww >= w:
                continue
            x, y = int(rng.integers(0, w - ww)), y_lo + int(rng.integers(0, max(1, room - hh)))
            box = (x, y, x + ww, y + hh, size, word, x0b, y0b)
            gap = size // 2   # words are not set touching
            if all(box[2] + gap <= o[0] or o[2] + gap <= box[0] or box[3] <= o[1] or o[3] <= box[1] for o in boxes):
                boxes.append(box)
    return boxes


def _add_words(img, rng, content_top, content_bot, edge):
    h, w = img.shape
    pil = Image.fromarray(img)
    draw = ImageDraw.Draw(pil)
    for x0, y0, _, _, size, word, ox, oy in place_words(h, w, content_top, content_bot, rng, edge):
        draw.text((x0 - ox, y0 - oy), word, fill=int(rng.integers(0, 70)), font=ImageFont.load_default(size=size), anchor="lt")
    return np.asarray(pil)


def degrade(img, rng, mode):
    if mode == "none":
        return img
    if mode not in ("page", "page+text"):
        raise ValueError(f"unknown degradation mode {mode!r}")
    p = draw_params(rng)
    words_rng = np.random.default_rng(int(rng.integers(2**31)))   # always drawn, so "page" and "page+text" share every other draw
    h, w = img.shape
    content = np.where((img < 128).sum(1) > 0)[0]   # rows with music, before anything is added
    content_top, content_bot = (int(content.min()), int(content.max())) if len(content) else (h // 2, h // 2)
    sh = max(2, int(h * p["neighbour_frac"])) if p["neighbour_ink_prob"] > 0.5 else 0   # neighbour-system ink strip height at each edge
    if mode == "page+text":   # words go on the clean page, so they get the same blur, rotation and JPEG as the music
        margin = int(3 * (p["bleed_frac"] + p["blur_frac"]) * h) + 2
        img = _add_words(img, words_rng, content_top - margin, content_bot + margin, sh)
    ink = 1 - img.astype(np.float32) / 255
    ink = ink * (1 - p["ink_unevenness"] * _smooth_noise(rng, h, w, 40))
    if sh:   # strip of staff-like ink cut off at the top and bottom, lifted from this line's own staff rows
        mid = h // 2
        strip = ink[mid - sh // 2: mid - sh // 2 + sh]
        ink[:sh] = np.maximum(ink[:sh], strip[::-1])
        ink[h - sh:] = np.maximum(ink[h - sh:], strip)
    ink_img = Image.fromarray((ink * 255).astype(np.uint8))
    bleed = p["bleed_frac"] * h
    if bleed > 0.05:
        ink_img = ink_img.filter(ImageFilter.GaussianBlur(bleed))
    ink = np.asarray(ink_img, np.float32) / 255
    paper = p["paper_grey"] - p["stain"] * _smooth_noise(rng, h, w, 120)
    out = np.clip(paper * (1 - ink), 0, 1)
    out = Image.fromarray((out * 255).astype(np.uint8))
    out = out.rotate(p["rotation_deg"], resample=Image.BICUBIC, fillcolor=int(255 * p["paper_grey"]))
    blur = p["blur_frac"] * h
    if blur > 0.05:
        out = out.filter(ImageFilter.GaussianBlur(blur))
    buf = io.BytesIO()
    out.save(buf, "JPEG", quality=int(p["jpeg_quality"]))
    return np.asarray(Image.open(buf).convert("L"))


def maybe_degrade(img, rng, share, mode):
    """Part B1: a fraction `share` of lines is degraded, the rest stays clean. mode 'olimpic' (T194, S1b): the paper's 8 operations plus margin paper from data/paper_bg (env OMR_PAPER_BG)."""
    if mode == "olimpic":
        return degrade_olimpic(img, rng, _paper_bg()) if rng.random() < share else img
    return degrade(img, rng, mode) if rng.random() < share else img


_BG = None


def _paper_bg():
    global _BG
    if _BG is None:
        import os
        from pathlib import Path
        d = Path(os.environ.get("OMR_PAPER_BG", Path(__file__).resolve().parent.parent / "data" / "paper_bg"))
        _BG = sorted(str(f) for f in d.glob("*.png"))
        assert _BG, f"--age olimpic needs paper patches in {d} (ops/paper_backgrounds.py)"
    return _BG


# --- T194 "second damage run": the operation list of the OLiMPiC paper (Mayer et al., arXiv 2403.13763, Sec. 5, "Augmentations"),
# each with 50% chance and random magnitude, in the paper's order; optional real paper texture from data/paper_bg (ops/paper_backgrounds.py).
# New code only: degrade() and AGE_RANGES above are unchanged. Brightness is read as an additive shift on the 0..1 scale (the paper
# says "random factor in [-0.5, 0.2]"; the paper's code was not read).
def _shift_rotate(img, dx, dy, deg):
    pil = Image.fromarray(img)
    if deg:
        pil = pil.rotate(deg, resample=Image.BICUBIC, fillcolor=255)
    return np.asarray(pil.transform(pil.size, Image.AFFINE, (1, 0, -dx, 0, 1, -dy), resample=Image.BILINEAR, fillcolor=255))


def paper_texture(img, rng, bg_files):
    """Multiply the page by a random real paper patch (tiled with mirroring to the image size), keeping the ink dark."""
    bg = np.asarray(Image.open(bg_files[int(rng.integers(len(bg_files)))]).convert("L"), np.float32)
    bg = bg / max(1.0, np.percentile(bg, 95))                  # paper level of the patch -> about 1.0
    h, w = img.shape
    reps = (h // bg.shape[0] + 2, w // bg.shape[1] + 2)
    tile = np.tile(np.block([[bg, bg[:, ::-1]], [bg[::-1], bg[::-1, ::-1]]]), (reps[0] // 2 + 1, reps[1] // 2 + 1))
    y0, x0 = int(rng.integers(bg.shape[0])), int(rng.integers(bg.shape[1]))
    tex = np.clip(tile[y0:y0 + h, x0:x0 + w], 0, 1.05)
    return (img.astype(np.float32) * tex).clip(0, 255).astype(np.uint8)


def degrade_olimpic(img, rng, bg_files=None, p=0.5):
    import cv2
    h, w = img.shape
    img = img.copy()
    # shift and rotation share one resample; each keeps its own 50% chance
    dx = float(rng.uniform(-8, 8)) if rng.random() < p else 0.0     # horizontal shift, at most 8 px
    deg = float(rng.uniform(-1, 1)) if rng.random() < p else 0.0    # rotation, at most 1 degree
    dy = float(rng.uniform(-4, 4)) if rng.random() < p else 0.0     # vertical shift, at most 4 px
    if dx or deg or dy:
        img = _shift_rotate(img, dx, dy, deg)
    if rng.random() < p:   # dilation or erosion on an ellipse with x semi-axis 1, y semi-axis 0.5 (3x1 kernel)
        k = np.ones((1, 3), np.uint8)
        img = cv2.erode(img, k) if rng.random() < 0.5 else cv2.dilate(img, k)   # erode of grey = thicker ink
    f = img.astype(np.float32) / 255
    if rng.random() < p:   # local negation: edge pixels (3x3 not all white or all black) flip with a probability up to 20%
        prob = rng.uniform(0, 0.2)
        mn = cv2.erode(img, np.ones((3, 3), np.uint8)); mx = cv2.dilate(img, np.ones((3, 3), np.uint8))
        uniform = ((mn > 127) & (mx > 127)) | ((mn <= 127) & (mx <= 127))   # all 9 pixels on the same side
        flip = ~uniform & (rng.random((h, w)) < prob)
        f = np.where(flip, 1 - f, f)
    if rng.random() < p:   # global negation of single pixels, probability up to 1%
        f = np.where(rng.random((h, w)) < rng.uniform(0, 0.01), 1 - f, f)
    if rng.random() < p:   # contrast by 2**u, u in [-1, 1], around the image mean
        f = (f - f.mean()) * 2.0 ** rng.uniform(-1, 1) + f.mean()
    if rng.random() < p:   # brightness shift in [-0.5, 0.2]
        f = f + rng.uniform(-0.5, 0.2)
    out = (np.clip(f, 0, 1) * 255).astype(np.uint8)
    return paper_texture(out, rng, bg_files) if bg_files else out
