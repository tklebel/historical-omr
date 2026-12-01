"""Scan-style degradation of a training line (stage 1c, issue #33). Image only, never the target.

mode "page": paper tone and stains, uneven ink, ink bleed, blur, JPEG, small rotation, neighbour-system ink clipped at the top and bottom.
mode "v2" (issue #132): every operation in V2, each with its own chance, sizes in staff spaces; see the v2 section at the end.
mode "page+text": the same as "page", then printed words in the free rows above and below the music (never on it, never on each other). Ranges are in docs/CONSTANTS.md (degrade.AGE_RANGES).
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
    return np.asarray(Image.fromarray((small * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC), np.float32) / 255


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
    out = out.rotate(p["rotation_deg"], resample=Image.Resampling.BICUBIC, fillcolor=int(255 * p["paper_grey"]))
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
    if mode == "v2":
        return degrade_v2(img, rng) if rng.random() < share else img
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
        pil = pil.rotate(deg, resample=Image.Resampling.BICUBIC, fillcolor=255)
    return np.asarray(pil.transform(pil.size, Image.Transform.AFFINE, (1, 0, -dx, 0, 1, -dy), resample=Image.Resampling.BILINEAR, fillcolor=255))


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


# --- v2 (issue #132): one look with every damage the team asked for on 2026-11-30 (DECISIONS D-2026-11-30-a). Image only.
# Sizes are in staff spaces (sp), measured on each line, so they mean the same on every renderer (sp 13-25 px at stored size).
# The line is scaled down to sp = WORK_SP px (never up) before the damage; load_image then resizes it to the model height.
# Every operation fires with its own chance at sizes drawn from its range (V2). draw_v2 returns the plan and degrade_v2 runs it,
# so a viewer or a test can run one operation at fixed sizes. Old looks above stay unchanged for the runs that used them.
WORK_SP = 14.0
V2 = {
    "symbol_shift": (0.7, {"dy": (0.02, 0.12), "dx": (0.02, 0.25)}),
    "staff_wave": (0.3, {"amp": (0.02, 0.08), "period": (6.0, 30.0)}),
    "ink_width": (0.8, {"mean": (-0.03, 0.03), "per_symbol": (0.0, 0.04), "along_stroke": (0.0, 0.03)}),
    "blotch": (0.35, {"rate": (0.5, 4.0), "swell": (0.03, 0.1)}),
    "ink_tone": (0.6, {"grey": (0.0, 0.3), "mottle": (0.0, 0.4)}),
    "broken_ink": (0.25, {"share": (0.01, 0.08)}),
    "bleed": (0.4, {"reach": (0.03, 0.08), "strength": (0.15, 0.4)}),
    "show_through": (0.3, {"opacity": (0.03, 0.15), "blur": (0.05, 0.25)}),
    "neighbour_ink": (0.3, {"height": (0.03, 0.12)}),
    "paper": (1.0, {"level": (0.72, 1.0), "contrast": (0.5, 1.5), "zoom": (0.7, 1.4)}),
    "stain": (0.3, {"strength": (0.02, 0.1), "size": (3.0, 15.0)}),
    "foxing": (0.25, {"rate": (0.3, 3.0), "strength": (0.05, 0.25)}),
    "crumple": (0.25, {"strength": (0.02, 0.1), "creases": (4.0, 16.0)}),
    "fold": (0.1, {"strength": (0.05, 0.2)}),
    "light": (0.5, {"strength": (0.03, 0.25)}),
    "page_curl": (0.3, {"amp": (0.1, 0.6)}),
    "rotation": (0.5, {"deg": (-1.0, 1.0)}),
    "shift": (0.5, {"dx": (-0.4, 0.4), "dy": (-0.2, 0.2)}),
    "perspective": (0.2, {"amount": (0.0, 0.02)}),
    "scan_blur": (0.4, {"sigma": (0.02, 0.07)}),
    "noise": (0.3, {"sigma": (0.005, 0.04)}),
    "bitonal": (0.12, {"threshold": (0.4, 0.65)}),
    "pixel_flip": (0.15, {"edge": (0.0, 0.2), "any": (0.0, 0.005)}),
    "contrast": (0.4, {"gamma": (0.75, 1.35), "factor": (0.75, 1.25)}),
    "jpeg": (0.6, {"quality": (30.0, 95.0)}),
}
_RECENT: list = []


def draw_v2(rng: np.random.Generator, force: dict | None = None) -> dict:
    """Which v2 operations fire and their sizes.

    Args:
        rng: generator; every operation draws its coin and sizes, so one forced operation does not shift the others.
        force: operation -> sizes (on at those sizes) or None (off); operations not named are drawn.

    Returns:
        operation -> {size name: value} for the operations that fire.
    """
    plan = {}
    for op, (chance, sizes) in V2.items():
        coin, drawn = rng.random(), {k: float(rng.uniform(lo, hi)) for k, (lo, hi) in sizes.items()}
        if force is not None and op in force:
            if force[op] is not None:
                plan[op] = {**drawn, **force[op]}
                for k, v in force[op].items():
                    lo, hi = sizes[k]
                    if not lo <= v <= hi:
                        raise ValueError(f"{op}.{k}={v} outside the range [{lo}, {hi}]")
        elif coin < chance:
            plan[op] = drawn
    return plan


def staff_geometry(ink: np.ndarray) -> tuple[np.ndarray, float, float]:
    """Staff-line mask, staff space and staff-line thickness (px) of a boolean ink image; 0.033 x height if no staff is found."""
    import cv2

    h, w = ink.shape
    runs = cv2.morphologyEx(ink.astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, max(25, w // 30) | 1), np.uint8))
    rows = np.flatnonzero(runs.sum(1) > 0.3 * w)
    groups = np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1) if len(rows) else []
    gaps = np.diff([g.mean() for g in groups])
    gaps = gaps[gaps < 1.5 * np.median(gaps)] if len(gaps) else gaps
    if not len(gaps):
        return np.zeros_like(ink), 0.033 * h, max(1.0, 0.0033 * h)
    keep = np.zeros(h, bool)
    keep[rows] = True
    return runs.astype(bool) & keep[:, None], float(np.median(gaps)), float(np.median([len(g) for g in groups]))


def _noise(rng: np.random.Generator, h: int, w: int, size: float) -> np.ndarray:
    """Smooth noise, mean 0.5 and SD about 0.17, features about `size` px; blurred fine grid, so no visible lattice."""
    import cv2

    step = max(1.0, size / 4)
    gh, gw = int(h / step) + 3, int(w / step) + 3
    g = cv2.GaussianBlur(rng.random((gh, gw), dtype=np.float32), (0, 0), 1.5)
    big = cv2.resize(g, (int(gw * step), int(gh * step)), interpolation=cv2.INTER_LINEAR)
    oy, ox = (int(rng.integers(0, max(1, big.shape[i] - (h, w)[i]))) for i in (0, 1))
    n = big[oy : oy + h, ox : ox + w]
    sub = n[::4, ::4]
    return np.clip((n - float(sub.mean())) * float(1 / (6 * sub.std() + 1e-6)) + 0.5, 0, 1)


def stochastic_tile(ex: np.ndarray, h: int, w: int, rng: np.random.Generator, cell: int) -> np.ndarray:
    """Cover h x w with random crops of exemplar `ex` on a lattice of `cell` px, blended by sin^2 windows (a partition of
    unity) with variance-preserving weights (Burley 2019, after Heitz and Neyret 2018), so no tile repeats in place."""
    ex = ex.astype(np.float32)
    c = int(min(cell, min(ex.shape) // 2))
    mu = float(ex.mean())
    win = np.sin(np.linspace(0, np.pi, 2 * c, endpoint=False, dtype=np.float32)) ** 2
    w2 = np.outer(win, win)
    acc = np.zeros((h + 3 * c, w + 3 * c), np.float32)
    ys, xs = range(0, h + c + 1, c), range(0, w + c + 1, c)
    oys = rng.integers(0, ex.shape[0] - 2 * c + 1, (len(ys), len(xs)))
    oxs = rng.integers(0, ex.shape[1] - 2 * c + 1, (len(ys), len(xs)))
    flips = rng.random((len(ys), len(xs), 2)) < 0.5
    for i, y0 in enumerate(ys):
        for j, x0 in enumerate(xs):
            patch = ex[oys[i, j] : oys[i, j] + 2 * c, oxs[i, j] : oxs[i, j] + 2 * c]
            patch = patch[::-1] if flips[i, j, 0] else patch
            patch = patch[:, ::-1] if flips[i, j, 1] else patch
            acc[y0 : y0 + 2 * c, x0 : x0 + 2 * c] += w2 * (patch - mu)
    ny, nx = np.zeros(acc.shape[0], np.float32), np.zeros(acc.shape[1], np.float32)
    for y0 in ys:
        ny[y0 : y0 + 2 * c] += win * win
    for x0 in xs:
        nx[x0 : x0 + 2 * c] += win * win
    return (mu + acc / np.sqrt(np.outer(ny, nx) + 1e-6))[c : c + h, c : c + w]


_PAPER = None


def paper_sources() -> tuple[list, list]:
    """(whole-page .npy files from $OMR_PAPER_PAGES, margin patch .png files from $OMR_PAPER_BG); either may be empty."""
    global _PAPER
    if _PAPER is None:
        import os
        from pathlib import Path

        data = Path(__file__).resolve().parent.parent / "data"
        pages = Path(os.environ.get("OMR_PAPER_PAGES", data / "paper_pages"))
        patches = Path(os.environ.get("OMR_PAPER_BG", data / "paper_bg"))
        _PAPER = (sorted(str(f) for f in pages.glob("*.npy")), sorted(str(f) for f in patches.glob("*.png")))
    return _PAPER


def _paper_texture(rng: np.random.Generator, h: int, w: int, sp: float, zoom: float) -> np.ndarray:
    """Paper texture with mean about 1: a crop of a whole blank page, or stochastic tiling of a page or a margin patch,
    or procedural fibres and grain when no file exists."""
    import cv2

    pages, patches = paper_sources()
    pick = rng.random()
    if pages and (pick < 0.7 or not patches):
        ex = np.load(pages[int(rng.integers(len(pages)))], mmap_mode="r")
    elif patches:
        f = patches[int(rng.integers(len(patches)))]
        ex = cv2.imread(f, cv2.IMREAD_GRAYSCALE)
        if ex is None:
            raise OSError(f"paper patch {f} cannot be read")
    else:
        grain = _noise(rng, h, w, 0.3 * sp) - 0.5
        fibre = cv2.GaussianBlur(rng.random((h, w), dtype=np.float32), (0, 0), sigmaX=0.6 * sp, sigmaY=0.05 * sp) - 0.5
        return 1 + 0.04 * grain + 0.25 * fibre
    th, tw = int(h / zoom), int(w / zoom)
    if ex.shape[0] >= th and ex.shape[1] >= tw:
        y, x = int(rng.integers(0, ex.shape[0] - th + 1)), int(rng.integers(0, ex.shape[1] - tw + 1))
        tex = np.asarray(ex[y : y + th, x : x + tw], np.float32)
    else:
        tex = stochastic_tile(np.asarray(ex), th, tw, rng, 96)
    tex = cv2.resize(tex, (w, h), interpolation=cv2.INTER_LINEAR)
    tex = tex[::-1] if rng.random() < 0.5 else tex
    tex = tex[:, ::-1] if rng.random() < 0.5 else tex
    return tex / max(1.0, float(np.percentile(tex[::4, ::4], 90)))


def _move_symbols(sym, lab, stats, rng, dy_max, dx_max):
    """Move each symbol by its own whole-pixel offset; a move that would touch another symbol or leave the image is dropped."""
    import cv2

    out = np.zeros_like(sym)
    out_lab = np.zeros(lab.shape, np.int32)
    n = len(stats)
    dys = np.rint(rng.uniform(-dy_max, dy_max, n)).astype(int)
    dxs = np.rint(rng.uniform(-dx_max, dx_max, n)).astype(int)
    for k in range(1, n):
        x, y, w, h, _ = stats[k]
        own = lab[y : y + h, x : x + w] == k
        piece = sym[y : y + h, x : x + w] * own
        dy, dx = dys[k], dxs[k]
        if dy or dx:
            ty, tx = y + dy - 1, x + dx - 1
            inside = ty >= 0 and tx >= 0 and ty + h + 2 <= lab.shape[0] and tx + w + 2 <= lab.shape[1]
            if inside:
                near = cv2.dilate(np.pad(own, 1).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
                other = lab[ty : ty + h + 2, tx : tx + w + 2]
                inside = not (near & (((other > 0) & (other != k)) | (out[ty : ty + h + 2, tx : tx + w + 2] > 0.3))).any()
            if not inside:
                dy = dx = 0
        region = out[y + dy : y + dy + h, x + dx : x + dx + w]
        np.maximum(region, piece, out=region)
        out_lab[y + dy : y + dy + h, x + dx : x + dx + w][own] = k
    return out, out_lab


def degrade_v2(img: np.ndarray, rng: np.random.Generator, plan: dict | None = None) -> np.ndarray:
    """Damage one clean line with the v2 operations of `plan` (default: draw_v2(rng)).

    Args:
        img: clean grey line, uint8, white paper.
        rng: numpy generator.
        plan: operation -> sizes, as from draw_v2.

    Returns:
        The damaged line, uint8, scaled so that one staff space is at most WORK_SP px.
    """
    import cv2

    plan = draw_v2(rng) if plan is None else plan
    half = cv2.resize(img, (max(8, img.shape[1] // 2), max(8, img.shape[0] // 2)), interpolation=cv2.INTER_AREA)
    sp = 2 * staff_geometry(half < 160)[1]
    if sp > WORK_SP:
        f = WORK_SP / sp
        img = cv2.resize(img, (max(8, round(img.shape[1] * f)), max(8, round(img.shape[0] * f))), interpolation=cv2.INTER_AREA)
    ink_bin = img < 128
    lines, sp, thick = staff_geometry(ink_bin)
    h, w = img.shape
    ink = 1 - img.astype(np.float32) / 255
    _RECENT.append(cv2.resize(ink, (max(8, w // 2), max(8, h // 2)), interpolation=cv2.INTER_AREA))
    del _RECENT[:-16]

    sym_bin = (ink_bin & ~lines).astype(np.uint8)
    bridge = np.maximum(cv2.morphologyEx(sym_bin, cv2.MORPH_CLOSE, np.ones(((int(thick) + 2) | 1, 1), np.uint8)), sym_bin)   # odd kernel, keeps every pixel
    n, lab, stats, _ = cv2.connectedComponentsWithStats(bridge, connectivity=8)
    lab = np.where(ink_bin, lab, 0)
    sym = ink * (lab > 0)
    line_ink = ink * lines
    if "symbol_shift" in plan:
        s = plan["symbol_shift"]
        sym, lab = _move_symbols(sym, lab, stats, rng, s["dy"] * sp, s["dx"] * sp)
    if "staff_wave" in plan:
        s = plan["staff_wave"]
        xs = np.arange(w, dtype=np.float32)
        phase = rng.uniform(0, 2 * np.pi)
        dy = s["amp"] * sp * (np.sin(2 * np.pi * xs / (s["period"] * sp) + phase) + 0.4 * _noise(rng, 1, w, 3 * sp)[0] - 0.2)
        mx, my = np.meshgrid(xs, np.arange(h, dtype=np.float32))
        line_ink = cv2.remap(line_ink, mx, my + dy[None, :], cv2.INTER_LINEAR)
    alpha = np.maximum(line_ink, sym)
    staff_rows = np.flatnonzero(lines.any(1))
    if "neighbour_ink" in plan and len(staff_rows):
        sh = max(2, int(h * plan["neighbour_ink"]["height"]))
        top, bot = int(staff_rows.min()), int(staff_rows.max()) + 1
        above = alpha[max(0, bot - sh) : bot]   # the system above leaves the bottom of its lower staff at our top edge
        below = alpha[top : top + sh]           # the system below leaves the top of its upper staff at our bottom edge
        alpha = np.concatenate([above, alpha, below])   # in new margin rows, so it never covers this line's own ink
        lab = np.pad(lab, ((len(above), len(below)), (0, 0)))
        h = alpha.shape[0]

    b = (alpha > 0.5).astype(np.uint8)
    if "ink_width" in plan or "blotch" in plan:
        din = cv2.distanceTransform(b, cv2.DIST_L2, 3)
        sd = np.where(b > 0, din - 0.5, 0.5 - cv2.distanceTransform(1 - b, cv2.DIST_L2, 3))
        delta = np.zeros((h, w), np.float32)
        if "ink_width" in plan:
            s = plan["ink_width"]
            labels = np.where((lab == 0) & (b > 0), n, lab)
            offs = rng.uniform(-1, 1, n + 1).astype(np.float32) * np.float32(s["per_symbol"] * sp)
            offs[n] *= 0.5
            m = b.astype(np.float32)
            field = cv2.GaussianBlur(offs[labels] * m, (0, 0), 0.4 * sp) / (cv2.GaussianBlur(m, (0, 0), 0.4 * sp) + 1e-3)
            delta += s["mean"] * sp + field + s["along_stroke"] * sp * (2 * _noise(rng, h, w, 0.8 * sp) - 1)
        if "blotch" in plan:
            s = plan["blotch"]
            ys, xs = np.nonzero(b & (lab > 0))
            bumps = np.zeros((h, w), np.float32)
            for i in rng.integers(0, len(ys), rng.poisson(s["rate"] * w / (10 * sp))) if len(ys) else []:
                bumps[ys[i], xs[i]] = rng.uniform(0.5, 1.0)
            r = 0.25 * sp
            delta += cv2.GaussianBlur(bumps, (0, 0), r) * np.float32(2 * np.pi * r * r * s["swell"] * sp)
        delta = np.maximum(delta, 0.75 - cv2.dilate(din, np.ones((5, 5), np.uint8)))
        alpha = np.clip(sd + delta + 0.5, 0, 1)
    if "broken_ink" in plan:
        gaps = _noise(rng, h, w, 0.25 * sp)
        cut = float(np.quantile(gaps[::4, ::4], plan["broken_ink"]["share"]))
        alpha = alpha * (0.35 + 0.65 * np.clip((gaps - cut) * 12, 0, 1))
    grey = 0.0
    if "ink_tone" in plan:
        s = plan["ink_tone"]
        grey = s["grey"]
        alpha = alpha * (1 - s["mottle"] * _noise(rng, h, w, 0.25 * sp))
    if "bleed" in plan:
        s = plan["bleed"]
        dist_out = cv2.distanceTransform(1 - (alpha > 0.5).astype(np.uint8), cv2.DIST_L2, 3)
        k = np.zeros((max(3, int(0.25 * sp)) | 1,) * 2, np.float32)
        k[k.shape[0] // 2] = 1
        centre = (k.shape[1] / 2 - 0.5, k.shape[0] / 2 - 0.5)
        turn = [cv2.getRotationMatrix2D(centre, rng.uniform(0, 180), 1) for _ in range(2)]
        k = cv2.warpAffine(k, turn[0], k.shape[::-1]) + cv2.warpAffine(k, turn[1], k.shape[::-1])
        fibre = cv2.filter2D(rng.random((h, w), dtype=np.float32), -1, np.asarray(k / max(1e-6, float(k.sum())), np.float32))
        fibre = np.clip((fibre - fibre.mean()) / (fibre.std() + 1e-6) * 0.5 + 0.5, 0, 1)
        halo = s["strength"] * np.exp(-dist_out / (s["reach"] * sp)) * np.clip((fibre - 0.45) * 4, 0, 1)
        alpha = np.maximum(alpha, halo * (dist_out > 0))

    paper = np.ones((h, w), np.float32)
    if "paper" in plan:
        s = plan["paper"]
        tex = _paper_texture(rng, h, w, sp, s["zoom"])
        paper = s["level"] * (1 + (tex - 1) * s["contrast"])
    if "stain" in plan:
        s = plan["stain"]
        m = np.clip((_noise(rng, h, w, s["size"] * sp) - 0.6) * 3, 0, 1)
        paper = paper * (1 - s["strength"] * (m + m * (1 - m)))
    if "foxing" in plan:
        s = plan["foxing"]
        spots = np.zeros((h, w), np.float32)
        for _ in range(rng.poisson(s["rate"] * w / (10 * sp))):
            r = max(1, round(rng.uniform(0.05, 0.3) * sp))
            cv2.circle(spots, (int(rng.integers(w)), int(rng.integers(h))), r, float(rng.uniform(0.3, 1.0)), -1, cv2.LINE_AA)
        paper = paper * (1 - s["strength"] * cv2.GaussianBlur(spots, (0, 0), 0.25 * sp))
    if "show_through" in plan:
        s = plan["show_through"]
        back = cv2.resize(_RECENT[int(rng.integers(len(_RECENT)))][:, ::-1], (w, h), interpolation=cv2.INTER_LINEAR)
        back = np.roll(back, (int(rng.integers(-h // 3, h // 3 + 1)), int(rng.integers(-w // 4, w // 4 + 1))), (0, 1))
        paper = paper * (1 - s["opacity"] * cv2.GaussianBlur(back, (0, 0), s["blur"] * sp))
    out = paper * (1 - alpha * (1 - grey))

    geometric = {"crumple", "fold", "page_curl", "shift", "rotation", "perspective"} & set(plan)
    mx, my = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    if "crumple" in plan or "fold" in plan:
        light_dir = rng.uniform(0, 2 * np.pi)
        if "crumple" in plan:
            hmap = np.zeros((h, w), np.float32)
            for _ in range(int(plan["crumple"]["creases"])):
                x0, y0, ang, a = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0, np.pi), rng.uniform(0.2, 1.0)
                hmap += np.abs((mx - x0) * float(a * np.sin(ang) / sp) - (my - y0) * float(a * np.cos(ang) / sp))
            gy, gx = np.gradient(hmap)
            shade = gx * float(np.cos(light_dir)) + gy * float(np.sin(light_dir))
            out = out * (1 + plan["crumple"]["strength"] * shade / (np.abs(shade).max() + 1e-6))
            mx, my = mx + 0.02 * sp * gx, my + 0.02 * sp * gy
        if "fold" in plan:
            ang = rng.uniform(1.3, 1.85)
            d = (mx - rng.uniform(0.2 * w, 0.8 * w)) * float(np.sin(ang) / sp) - (my - h / 2) * float(np.cos(ang) / sp)
            band = np.exp(-np.abs(d) / 0.6)
            out = out * (1 + plan["fold"]["strength"] * band * (np.sign(d) * float(np.cos(light_dir)) - 0.5))
    if "page_curl" in plan:
        my = my + plan["page_curl"]["amp"] * sp * ((2 * mx / w - 1) ** 2 - 0.5) * rng.choice([-1.0, 1.0])
    if "shift" in plan:
        mx, my = mx - plan["shift"]["dx"] * sp, my - plan["shift"]["dy"] * sp
    if "rotation" in plan:
        t = float(np.deg2rad(plan["rotation"]["deg"]))
        c, s_, cx, cy = float(np.cos(t)), float(np.sin(t)), w / 2, h / 2
        mx, my = cx + (mx - cx) * c - (my - cy) * s_, cy + (mx - cx) * s_ + (my - cy) * c
    if "perspective" in plan:
        corners = np.array([[0, 0], [w, 0], [w, h], [0, h]], np.float32)
        moved = corners + rng.uniform(-1, 1, (4, 2)).astype(np.float32) * np.float32(plan["perspective"]["amount"] * h)
        a, b_, c_, d, e, f, g, h_, i = (float(v) for v in cv2.getPerspectiveTransform(corners, moved).ravel())
        z = g * mx + h_ * my + i
        mx, my = (a * mx + b_ * my + c_) / z, (d * mx + e * my + f) / z
    if geometric:
        out = cv2.remap(out, mx.astype(np.float32), my.astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)

    if "light" in plan:
        t = rng.uniform(0, 2 * np.pi)
        ramp = ((mx - w / 2) * float(np.cos(t) / max(w, h)) + (my - h / 2) * float(np.sin(t) / max(w, h))) + 0.5
        out = out * (1 - plan["light"]["strength"] * np.clip(ramp, 0, 1))
    if "scan_blur" in plan:
        out = cv2.GaussianBlur(out, (0, 0), plan["scan_blur"]["sigma"] * sp)
    if "noise" in plan:
        out = out + rng.normal(0, plan["noise"]["sigma"], (h, w)).astype(np.float32)
    if "bitonal" in plan:
        out = (out > plan["bitonal"]["threshold"] * float(np.percentile(out[::4, ::4], 90))).astype(np.float32)
    if "pixel_flip" in plan:
        s = plan["pixel_flip"]
        u8 = (np.clip(out, 0, 1) * 255).astype(np.uint8)
        mn, mxv = cv2.erode(u8, np.ones((3, 3), np.uint8)), cv2.dilate(u8, np.ones((3, 3), np.uint8))
        edge = ~(((mn > 127) & (mxv > 127)) | ((mn <= 127) & (mxv <= 127)))
        flip = (edge & (rng.random((h, w)) < s["edge"])) | (rng.random((h, w)) < s["any"])
        out = np.where(flip, 1 - np.clip(out, 0, 1), out)
    if "contrast" in plan:
        s = plan["contrast"]
        out = np.clip(out, 0, 1) ** s["gamma"]
        out = (out - out.mean()) * s["factor"] + out.mean()
    out = (np.clip(out, 0, 1) * 255).astype(np.uint8)
    if "jpeg" in plan:
        out = np.asarray(cv2.imdecode(cv2.imencode(".jpg", out, [cv2.IMWRITE_JPEG_QUALITY, int(plan["jpeg"]["quality"])])[1], cv2.IMREAD_GRAYSCALE))
    return out
