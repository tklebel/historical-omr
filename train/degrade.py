"""Scan-style degradation of a training line (stage 1c, issue #33). Image only, never the target.

mode "page": paper tone and stains, uneven ink, ink bleed, blur, JPEG, small rotation, neighbour-system ink clipped at the top and bottom.
mode "page+text": the same, then printed words in the top and bottom margins. Ranges are in docs/CONSTANTS.md (degrade.AGE_RANGES).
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
WORDS = ["Allegro", "p", "mf", "cresc.", "dolce", "Lie-be", "und", "Herz", "ritard.", "Andante", "sempre", "Ped.", "la", "Gott"]
TEXT_BAND = 0.3                       # words only in the top and bottom 30% of rows


def draw_params(rng):
    return {k: float(rng.uniform(lo, hi)) for k, (lo, hi) in AGE_RANGES.items()}


def _smooth_noise(rng, h, w, cell):
    small = rng.random((max(2, h // cell + 2), max(2, w // cell + 2))).astype(np.float32)
    return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.BICUBIC), np.float32) / 255


def _add_words(img, rng):
    h, w = img.shape
    pil = Image.fromarray(img)
    draw = ImageDraw.Draw(pil)
    band = int(h * TEXT_BAND)
    size = max(8, int(h * 0.09))
    font = ImageFont.load_default(size=size)
    for top in (True, False):
        for _ in range(int(rng.integers(1, 4))):
            y0 = int(rng.integers(0, max(1, band - size))) if top else int(rng.integers(h - band, max(h - band + 1, h - size)))
            draw.text((int(rng.integers(0, max(1, w - 8 * size))), y0), str(rng.choice(WORDS)), fill=int(rng.integers(0, 70)), font=font)
    return np.asarray(pil)


def degrade(img, rng, mode):
    if mode == "none":
        return img
    if mode not in ("page", "page+text"):
        raise ValueError(f"unknown degradation mode {mode!r}")
    p = draw_params(rng)
    h, w = img.shape
    ink = 1 - img.astype(np.float32) / 255
    ink = ink * (1 - p["ink_unevenness"] * _smooth_noise(rng, h, w, 40))
    if p["neighbour_ink_prob"] > 0.5:   # strip of staff-like ink cut off at the top and bottom, lifted from this line's own staff rows
        sh = max(2, int(h * p["neighbour_frac"]))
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
    out = np.asarray(Image.open(buf).convert("L"))
    return _add_words(out, rng) if mode == "page+text" else out


def maybe_degrade(img, rng, share, mode):
    """Part B1: a fraction `share` of lines is degraded, the rest stays clean."""
    return degrade(img, rng, mode) if rng.random() < share else img
