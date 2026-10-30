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
            if all(box[2] <= o[0] or o[2] <= box[0] or box[3] <= o[1] or o[3] <= box[1] for o in boxes):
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
    h, w = img.shape
    content = np.where((img < 128).sum(1) > 2)[0]   # rows with music, before anything is added
    content_top, content_bot = (int(content.min()), int(content.max())) if len(content) else (h // 2, h // 2)
    ink = 1 - img.astype(np.float32) / 255
    ink = ink * (1 - p["ink_unevenness"] * _smooth_noise(rng, h, w, 40))
    edge = 0
    if p["neighbour_ink_prob"] > 0.5:   # strip of staff-like ink cut off at the top and bottom, lifted from this line's own staff rows
        sh = max(2, int(h * p["neighbour_frac"]))
        mid = h // 2
        strip = ink[mid - sh // 2: mid - sh // 2 + sh]
        edge = sh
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
    out = np.asarray(Image.open(buf).convert("L"))
    if mode == "page":
        return out
    move = int(0.5 * w * np.sin(np.radians(abs(p["rotation_deg"])))) + int(3 * (p["bleed_frac"] + p["blur_frac"]) * h) + 2   # rotation and blur shift the music
    return _add_words(out, rng, content_top - move, content_bot + move, edge)


def maybe_degrade(img, rng, share, mode):
    """Part B1: a fraction `share` of lines is degraded, the rest stays clean."""
    return degrade(img, rng, mode) if rng.random() < share else img
