"""Damage viewer: one local HTML page that shows every scan-damage look of the training runs on real training lines.

Every picture comes from the training code. train_smt.load_image pads, damages and resizes a line to the model's
input height. The "as trained" views call it with --age none, page, page+text or olimpic and then apply the SMT
augment, as every training step does. The single-operation views run the same functions with one operation on at a
fixed size: degrade_olimpic through ScriptedRng, degrade through fixed draw_params, and the SMT augment classes with
probability 1. ScriptedRng fails when degrade_olimpic draws in another order or a size lies outside its code range.

Usage, from the repository root (needs data/raw/git/smt and the paper patches in data/paper_bg or $OMR_PAPER_BG):
    python ops/damage_viewer.py          public build from samples/ only -> docs/damage_viewer.html
    python ops/damage_viewer.py --lab    adds the lab training sets in data/datasets -> damage_viewer_lab.html
    python ops/damage_viewer.py --lab --lines 2 --out docs/damage_viewer_lab.html    the published copy (GitHub takes files < 100 MB)

To try a new damage: write f(img, rng) -> img (uint8 grey line at its stored size, before the resize), add a Facet
with group NEW to FACETS, rerun, and open the page.
"""

import argparse
import base64
import datetime
import html
import io
import json
import math
import os
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from unittest import mock

import numpy as np
import torch
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "train"))
import degrade as D
import train_smt as T
from data_augmentation import transforms_custom as TC
from torchvision import transforms

AS_TRAINED, V2, OLIMPIC, PAGE, SMT, NEW = (
    "As trained (load_image + SMT augment)",
    "--age v2, one operation",
    "--age olimpic, one operation",
    "--age page, one setting",
    "SMT augment, one transform",
    "New ideas",
)
ON, OFF = 0.0, 0.999


class ScriptedRng:
    """Generator stand-in for degrade_olimpic: scalar draws come from `script` in call order, array draws from `rng`.

    Args:
        script: values for the scalar calls random(), uniform(lo, hi) and integers(n), in the order the code makes them.
        rng: real generator for array draws (pixel noise).
    """

    def __init__(self, script: list[float], rng: np.random.Generator):
        self.script, self.rng = list(script), rng

    def _next(self, lo: float = -math.inf, hi: float = math.inf) -> float:
        assert self.script, "degrade_olimpic drew more scalars than the script holds: update the script to the code"
        value = self.script.pop(0)
        assert lo <= value <= hi, f"size {value} outside the code range [{lo}, {hi}]"
        return value

    def random(self, size: tuple | None = None) -> float | np.ndarray:
        return self.rng.random(size) if size is not None else self._next()

    def uniform(self, lo: float, hi: float) -> float:
        return self._next(lo, hi)

    def integers(self, n: int) -> int:
        return int(self._next(0, n - 1))


OLIMPIC_OPS = [
    "shift_x",
    "rotate",
    "shift_y",
    "ink_width",
    "local_negation",
    "global_negation",
    "contrast",
    "brightness",
]


def olimpic_one(op: str, size: float) -> Callable:
    """degrade_olimpic with only `op` on, at `size`, and no paper texture."""
    script = [x for name in OLIMPIC_OPS for x in ([ON, size] if name == op else [OFF])]

    def f(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        scripted = ScriptedRng(script, rng)
        out = D.degrade_olimpic(img, scripted, None)
        assert not scripted.script, (
            "degrade_olimpic drew fewer scalars than the script holds: update the script to the code"
        )
        return out

    return f


def paper_only(patch: int) -> Callable:
    """degrade_olimpic with every operation off and paper patch number `patch` (sorted file list of _paper_bg)."""

    def f(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        scripted = ScriptedRng([OFF] * len(OLIMPIC_OPS) + [patch, 0, 0], rng)
        out = D.degrade_olimpic(img, scripted, D._paper_bg())
        assert not scripted.script
        return out

    return f


NEUTRAL = {
    "paper_grey": 1.0,
    "stain": 0.0,
    "ink_unevenness": 0.0,
    "bleed_frac": 0.0,
    "blur_frac": 0.0,
    "jpeg_quality": 90.0,
    "rotation_deg": 0.0,
    "neighbour_ink_prob": 0.0,
    "neighbour_frac": 0.03,
}


def page_one(mode: str = "page", **setting: float) -> Callable:
    """degrade(mode) with every AGE_RANGES setting neutral except `setting`; each value must lie in AGE_RANGES."""
    params = {**NEUTRAL, **setting}
    for key, value in params.items():
        lo, hi = D.AGE_RANGES[key]
        assert lo <= value <= hi, f"{key}={value} outside AGE_RANGES [{lo}, {hi}]"

    def f(img: np.ndarray, rng: np.random.Generator) -> np.ndarray:
        with mock.patch.object(D, "draw_params", lambda _rng: dict(params)):
            return D.degrade(img, rng, mode)

    return f


def smt_one(transform: Callable) -> Callable:
    """One SMT augment transform on the resized line, as augment() applies it (PIL grey in, grey out)."""
    return lambda img: np.asarray(transform(Image.fromarray(img)).convert("L"))


def perspective(scale: float) -> Callable:
    return smt_one(
        transforms.RandomPerspective(
            distortion_scale=scale,
            p=1.0,
            interpolation=transforms.InterpolationMode.BILINEAR,
            fill=255,
        )
    )


@dataclass
class Facet:
    """One way to damage a line, shown at a few sizes.

    Args:
        key: short id.
        group: one of the group names above.
        label: name on the page.
        what: what it does, its range and chance in training.
        levels: level label -> damage function. Before the resize: f(img, rng) -> img; after it: f(img) -> img.
        after_resize: True for the SMT augment transforms, which act on the model-size picture.
    """

    key: str
    group: str
    label: str
    what: str
    levels: dict[str, Callable]
    after_resize: bool = False


MODES = {
    "none": (
        "No damage",
        "SMT augment only.",
        (
            "SMT control smt.matched.lmx.256k s0-s2 (olimpic-synthetic-lmx, 8,000 lines, 256,000 steps): 0.2566 (n=3). "
            "Stage 1b (pdmx-piano-norm) and stage 1n (grandstaff-norm, mix), 40,000 steps. "
            "7B Qwen2.5-VL a3 (olimpic-synthetic-lmx, 2,000 steps): 0.2436 (n=3)."
        ),
    ),
    "page": (
        "--age page",
        (
            "Paper tone 0.78-1.0, stains 0-0.15, uneven ink 0-50%, ink bleed 0-0.4% and blur 0-0.6% of the height, "
            "JPEG quality 35-90, rotation -1 to +1 degree, neighbour-system ink strips (chance 50%); every size drawn "
            "per line from AGE_RANGES."
        ),
        (
            "beat1.age.s0 (olimpic-synthetic-lmx, 8,000 lines, 256,000 steps): 0.2558 (n=1). "
            "Stage 1c arm 1c-a s0-s2 (pdmx-piano-norm, 8,000 lines, 40,000 steps): no row in the current score ledger."
        ),
    ),
    "page+text": (
        "--age page+text",
        "page plus 1 to 3 printed words in the free rows above and below the music.",
        "Stage 1c arm 1c-b s0-s2 (pdmx-piano-norm, 8,000 lines, 40,000 steps): no row in the current score ledger.",
    ),
    "olimpic": (
        "--age olimpic",
        (
            "The 8 operations of the OLiMPiC paper, each with chance 50%: shift x up to 8 px, rotation up to 1 degree, "
            "shift y up to 4 px, erosion or dilation (1x3), local negation up to 20%, global negation up to 1%, "
            "contrast x2^u (u in [-1, 1]), brightness -0.5 to +0.2. Then a real paper patch on every line."
        ),
        (
            "beat1.agepaper s0-s2 (olimpic-synthetic-lmx, 8,000 lines, 256,000 steps): 0.2344 (n=3). "
            "beat2.agerender.s0, beat3.agerender.s1-s2 (plus rendered-128k-lmx, 16,000 lines): 0.2043 (n=3)."
        ),
    ),
    "v2": (
        "--age v2",
        (
            "Every operation of the '--age v2' group, each with its own chance, sizes in staff spaces: per-symbol shifts and "
            "ink width, swelling, fading, fibre bleed, show-through, whole-page or stochastically tiled paper, stains, "
            "foxing, crumple, fold, light, page curl, rotation, shift, perspective, blur, noise, bitonal, pixel flips, "
            "contrast, JPEG. Training with v2 turns the SMT augment off, so both views show the same picture."
        ),
        "Not trained yet: issue #132 proposes the beat2 recipe (16,000 lines, 256,000 steps) with --age v2.",
    ),
}
V2_WHAT = {
    "symbol_shift": "Each symbol moves by its own offset, up to dy staff spaces up or down (a pitch step is 0.5) and dx sideways; "
    "a move that would touch another symbol is dropped. Uneven gaps, same notes.",
    "staff_wave": "Staff lines bend by up to amp staff spaces along a wave of the given period (staff spaces).",
    "ink_width": "Stroke width changes by mean, plus a different amount per symbol and along each stroke (quill pressure); "
    "strokes keep a core, so nothing vanishes. Staff lines get half the per-symbol change.",
    "blotch": "Ink pools: strokes of symbols swell locally (rate per 10 staff spaces, swell in staff spaces); no new marks.",
    "ink_tone": "Ink is grey instead of black (grey) and its density varies in small patches (mottle).",
    "broken_ink": "A share of the ink fades to a third, as with too little ink on the plate.",
    "bleed": "Ink feathers into the paper along random fibres near each stroke (reach in staff spaces); not a blur.",
    "show_through": "A mirrored, blurred line from the back of the page (another recent training line) shows through.",
    "neighbour_ink": "Cut-off ink of the systems above and below at the top and bottom edge (height: share of the line).",
    "paper": "Real paper: a crop of a whole blank page, or a margin patch tiled without repeats (variance-preserving "
    "stochastic tiling); level, contrast and zoom vary.",
    "stain": "Soft water or dirt stains with a slightly darker rim, size in staff spaces.",
    "foxing": "Small soft brownish spots (rate per 10 staff spaces).",
    "crumple": "Crumpled paper: facets from random creases shade the page and shift it slightly.",
    "fold": "One fold across the line: a light and a dark band along the crease.",
    "light": "Uneven light across the scan.",
    "page_curl": "The page bows near the binding: the line bends by up to amp staff spaces.",
    "rotation": "Rotation in degrees.",
    "shift": "Shift in staff spaces.",
    "perspective": "Corners move by up to amount x line height (camera or scanner skew).",
    "scan_blur": "Scan blur, sigma in staff spaces.",
    "noise": "Sensor noise (SD on the 0-1 scale).",
    "bitonal": "Black-and-white scan: everything darker than threshold x paper level becomes black.",
    "pixel_flip": "OLiMPiC local and global negation: edge pixels and any pixels flip.",
    "contrast": "Gamma and contrast change.",
    "jpeg": "JPEG compression at the given quality.",
}
AUGMENT_ROW = (
    "SMT augment (every training line of every look, after the resize)",
    (
        "6 transforms, each with chance 20%: perspective 0-0.3, elastic distortion, random projective warp 16 px, "
        "erosion or dilation 1-3 px, brightness x0.01-1, contrast x0.01-1."
    ),
    "Every SMT run and the 7B runs (train/train_vlm.py).",
)


def paper_levels() -> dict[str, Callable]:
    """Lightest, median and darkest paper patch by mean grey."""
    files = D._paper_bg()
    means = [float(np.asarray(Image.open(f).convert("L")).mean()) for f in files]
    order = np.argsort(means)
    picks = {
        "lightest": order[-1],
        "median": order[len(order) // 2],
        "darkest": order[0],
    }
    return {f"{name} ({Path(files[i]).name})": paper_only(int(i)) for name, i in picks.items()}


def v2_one(op: str, sizes: dict) -> Callable:
    """degrade_v2 with only `op` on, at `sizes`."""
    off = dict.fromkeys(D.V2)
    return lambda img, rng: D.degrade_v2(img, rng, D.draw_v2(rng, off | {op: sizes}))


def v2_facets() -> list[Facet]:
    """Each v2 operation alone at a third, two thirds and all of each size range."""
    out = []
    for op, (chance, ranges) in D.V2.items():
        levels = {}
        for q in (1 / 3, 2 / 3, 1.0):
            sizes = {k: round(lo + (hi - lo) * q, 4) for k, (lo, hi) in ranges.items()}
            levels[", ".join(f"{k} {v:g}" for k, v in sizes.items())] = v2_one(op, sizes)
        out.append(Facet(f"v_{op}", V2, op.replace("_", " "), f"{V2_WHAT[op]} Chance {chance:.0%}.", levels))
    return out


def build_facets() -> list[Facet]:
    o = olimpic_one
    return [
        Facet(
            "o_shift_x",
            OLIMPIC,
            "Horizontal shift",
            "Shift in x, at most 8 px at the stored size. Chance 50%.",
            {
                "-8 px": o("shift_x", -8.0),
                "+4 px": o("shift_x", 4.0),
                "+8 px": o("shift_x", 8.0),
            },
        ),
        Facet(
            "o_rotate",
            OLIMPIC,
            "Rotation",
            "Rotation, at most 1 degree. Chance 50%.",
            {
                "-1°": o("rotate", -1.0),
                "+0.5°": o("rotate", 0.5),
                "+1°": o("rotate", 1.0),
            },
        ),
        Facet(
            "o_shift_y",
            OLIMPIC,
            "Vertical shift",
            "Shift in y, at most 4 px at the stored size. Chance 50%.",
            {
                "-4 px": o("shift_y", -4.0),
                "+2 px": o("shift_y", 2.0),
                "+4 px": o("shift_y", 4.0),
            },
        ),
        Facet(
            "o_ink_width",
            OLIMPIC,
            "Ink width",
            "Erosion (thicker ink) or dilation (thinner ink) with a 1x3 kernel, either with chance 50%. Chance 50%.",
            {"thicker": o("ink_width", 0.0), "thinner": o("ink_width", 0.9)},
        ),
        Facet(
            "o_local_neg",
            OLIMPIC,
            "Local negation",
            "Pixels on ink edges flip black/white with a chance of up to 20%. Chance 50%.",
            {
                "5%": o("local_negation", 0.05),
                "10%": o("local_negation", 0.1),
                "20%": o("local_negation", 0.2),
            },
        ),
        Facet(
            "o_global_neg",
            OLIMPIC,
            "Global negation",
            "Any pixel flips with a chance of up to 1%. Chance 50%.",
            {
                "0.25%": o("global_negation", 0.0025),
                "0.5%": o("global_negation", 0.005),
                "1%": o("global_negation", 0.01),
            },
        ),
        Facet(
            "o_contrast",
            OLIMPIC,
            "Contrast",
            "Contrast times 2^u around the mean, u in [-1, 1]. Chance 50%.",
            {
                "x0.5": o("contrast", -1.0),
                "x1.41": o("contrast", 0.5),
                "x2": o("contrast", 1.0),
            },
        ),
        Facet(
            "o_brightness",
            OLIMPIC,
            "Brightness",
            "Brightness shift in [-0.5, 0.2] on the 0-1 scale. Chance 50%.",
            {
                "-0.5": o("brightness", -0.5),
                "-0.25": o("brightness", -0.25),
                "+0.2": o("brightness", 0.2),
            },
        ),
        Facet(
            "o_paper",
            OLIMPIC,
            "Paper texture",
            "The line times a real paper patch, mirrored and tiled to the line "
            "size. Patches: 449 blank margins of Bavarian State Library scans, Public Domain Mark. Always on in "
            "--age olimpic.",
            paper_levels(),
        ),
        Facet(
            "p_paper",
            PAGE,
            "Paper tone",
            "Background grey level, 0.78 to 1.0 (white).",
            {"0.78": page_one(paper_grey=0.78), "0.89": page_one(paper_grey=0.89)},
        ),
        Facet(
            "p_stain",
            PAGE,
            "Stains",
            "Low-frequency darkening, strength 0 to 0.15.",
            {
                "0.05": page_one(stain=0.05),
                "0.10": page_one(stain=0.1),
                "0.15": page_one(stain=0.15),
            },
        ),
        Facet(
            "p_uneven",
            PAGE,
            "Uneven ink",
            "Share of ink lost by smooth noise, 0 to 50%.",
            {
                "17%": page_one(ink_unevenness=0.17),
                "33%": page_one(ink_unevenness=0.33),
                "50%": page_one(ink_unevenness=0.5),
            },
        ),
        Facet(
            "p_bleed",
            PAGE,
            "Ink bleed",
            "Blur of the ink only, 0 to 0.4% of the line height.",
            {
                "0.13%": page_one(bleed_frac=0.0013),
                "0.27%": page_one(bleed_frac=0.0027),
                "0.4%": page_one(bleed_frac=0.004),
            },
        ),
        Facet(
            "p_blur",
            PAGE,
            "Scan blur",
            "Blur of the whole line, 0 to 0.6% of the line height.",
            {
                "0.2%": page_one(blur_frac=0.002),
                "0.4%": page_one(blur_frac=0.004),
                "0.6%": page_one(blur_frac=0.006),
            },
        ),
        Facet(
            "p_jpeg",
            PAGE,
            "JPEG",
            "JPEG at quality 35 to 90. Always on in --age page; the other page views use 90.",
            {
                "q35": page_one(jpeg_quality=35.0),
                "q60": page_one(jpeg_quality=60.0),
                "q90": page_one(jpeg_quality=90.0),
            },
        ),
        Facet(
            "p_rotate",
            PAGE,
            "Rotation",
            "Rotation, -1 to +1 degree.",
            {
                "-1°": page_one(rotation_deg=-1.0),
                "+0.5°": page_one(rotation_deg=0.5),
                "+1°": page_one(rotation_deg=1.0),
            },
        ),
        Facet(
            "p_neighbour",
            PAGE,
            "Neighbour-system ink",
            "Strips of this line's own staff rows pasted at the top and "
            "bottom edge, as if the systems above and below were cut. Chance 50%; height 3% to 12% of the line.",
            {f"{h:.0%}": page_one(neighbour_ink_prob=1.0, neighbour_frac=h) for h in (0.03, 0.075, 0.12)},
        ),
        Facet(
            "p_words",
            PAGE,
            "Printed words (page+text)",
            "1 to 3 words such as Allegro, dolce, Lie-be in the free rows "
            "above and below the music; only in --age page+text.",
            {f"draw {i}": page_one("page+text") for i in (1, 2, 3)},
        ),
        Facet(
            "s_perspective",
            SMT,
            "Perspective",
            "Random perspective warp, distortion 0 to 0.3. Chance 20%.",
            {"0.1": perspective(0.1), "0.2": perspective(0.2), "0.3": perspective(0.3)},
            True,
        ),
        Facet(
            "s_elastic",
            SMT,
            "Elastic distortion",
            "Mesh warp on a 1x1 to 3x3 grid, 1 to 20 px along one axis. Chance 20%.",
            {
                f"grid 3, {m} px {ax}": smt_one(TC.ElasticDistortion((3, 3), mag, (1, 1)))
                for m, ax, mag in (
                    (10, "x", (10, 1)),
                    (20, "x", (20, 1)),
                    (20, "y", (1, 20)),
                )
            },
            True,
        ),
        Facet(
            "s_projective",
            SMT,
            "Random projective",
            "Random projective warp of the corners, up to 16 px. Chance 20%.",
            {f"draw {i}": smt_one(TC.RandomTransform(16)) for i in (1, 2, 3)},
            True,
        ),
        Facet(
            "s_ink",
            SMT,
            "Erosion / dilation",
            "Erosion (thicker ink) or dilation (thinner ink), kernel 1 to 3 by 1 to 3 px at model size. Chance 20%.",
            {
                "erode 2x2": smt_one(TC.Erosion((2, 2), 1)),
                "erode 3x3": smt_one(TC.Erosion((3, 3), 1)),
                "dilate 2x2": smt_one(TC.Dilation((2, 2), 1)),
                "dilate 3x3": smt_one(TC.Dilation((3, 3), 1)),
            },
            True,
        ),
        Facet(
            "s_brightness",
            SMT,
            "Brightness",
            "Pixel values times a factor in [0.01, 1]; low factors make the line almost black. Chance 20%.",
            {f"x{b}": smt_one(TC.BrighnessAjust(b)) for b in (0.01, 0.3, 0.7)},
            True,
        ),
        Facet(
            "s_contrast",
            SMT,
            "Contrast",
            "Contrast times a factor in [0.01, 1]; low factors make the line flat grey. Chance 20%.",
            {f"x{c}": smt_one(TC.ContrastAdjust(c)) for c in (0.01, 0.3, 0.7)},
            True,
        ),
    ]


def augment(img: np.ndarray) -> np.ndarray:
    return (T.augment(img)[0].numpy() * 255).round().astype(np.uint8)


def picture(
    path: str,
    pad: float,
    seed: int,
    mode: str = "none",
    damage: Callable | None = None,
    after: Callable | None = None,
) -> np.ndarray:
    """The model-size line from train_smt.load_image, with `mode` or `damage` in place of maybe_degrade, then `after`."""
    np.random.seed(seed)
    torch.manual_seed(seed)
    if damage is None:
        img = T.load_image(path, pad, (mode, 1.0))
    else:
        with mock.patch.object(T, "maybe_degrade", lambda im, rng, share, m: damage(im, rng)):
            img = T.load_image(path, pad, ("viewer", 1.0))
    return after(img) if after else img


def uri(img: np.ndarray) -> str:
    buf = io.BytesIO()
    Image.fromarray(img).save(buf, "WEBP", lossless=True, method=6)
    return "data:image/webp;base64," + base64.b64encode(buf.getvalue()).decode()


def readable(path: str) -> str:
    """A train.jsonl image path; owner-only absolute paths fall back to the same file under data/datasets."""
    p = Path(path) if Path(path).is_absolute() else ROOT / path
    return str(p) if os.access(p, os.R_OK) else str(T.DATASETS / path.split("/datasets/", 1)[-1])


def render_line(path: str, pad: float, facets: list[Facet], draws: int) -> dict:
    clean = picture(path, pad, 0)
    out = {"clean": uri(clean), "img": {}, "aug": {}}
    for mode in MODES:
        plain = [picture(path, pad, s, mode) for s in range(draws)] if mode != "none" else [clean]
        out["img"][mode] = [uri(x) for x in plain]
        after = None if mode == "v2" else augment  # train_smt.py turns the SMT augment off for --age v2
        out["aug"][mode] = [uri(picture(path, pad, s, mode, after=after)) for s in range(draws)]
    for f in facets:
        out["img"][f.key] = [
            uri(picture(path, pad, i, after=fn) if f.after_resize else picture(path, pad, i, damage=fn))
            for i, fn in enumerate(f.levels.values())
        ]
    return out


SAMPLE_SYN = ROOT / "samples" / "olimpic_synthetic_8"
SAMPLE_SCAN = ROOT / "samples" / "olimpic_scanned_20" / "images"
LAB_SETS = {
    "olimpic-synthetic-lmx": "OLiMPiC synthetic (CC BY-SA). In every SMT run: control, page, olimpic, beat2/beat3.",
    "rendered-128k-lmx": (
        "Our MuseScore and Verovio renders (lab only). In beat2.agerender and beat3.agerender with --age olimpic. "
        "Render-time variety only (renderer, font, scale), no damage at render time. Lines chosen with the leak "
        "list in rendered-128k-lmx; the copy the cluster runs read was not compared."
    ),
    "pdmx-piano-norm": "PDMX piano lines (lab only). Stage 1b (none) and stage 1c (page, page+text); padded 1.4x.",
    "grandstaff-norm": "GrandStaff (lab only). Stage 1n (none).",
}


def datasets(lab: bool, n_lines: int) -> list[dict]:
    if not lab:
        with open(SAMPLE_SYN / "lines.jsonl") as fh:
            rows = [json.loads(line) for line in fh][:n_lines]
        return [
            {
                "name": "olimpic-synthetic (samples/olimpic_synthetic_8)",
                "note": (
                    "OLiMPiC synthetic training lines, CC BY-SA (Mayer et al., ICDAR 2024; OpenScore Lieder). "
                    "Lab sets (rendered-128k-lmx, pdmx-piano-norm, grandstaff-norm) are only in the --lab build."
                ),
                "rows": [(r["id"], str(SAMPLE_SYN / r["image"]), 1.0) for r in rows],
            }
        ]
    excluded = T.excluded

    def excluded_here(src: str) -> set[str]:
        """The shared data folder keeps the rendered-128k leak list only under rendered-128k-lmx."""
        return excluded(src if (T.DATASETS / src / "leak_check.json").exists() else f"{src}-lmx")

    with mock.patch.object(T, "excluded", excluded_here):
        return [
            {
                "name": name,
                "note": note,
                "rows": [
                    (r["id"], readable(r["image"]), T.STAFF_PAD.get(name, 1.0)) for r in T.select(f"{name}:1", n_lines)
                ],
            }
            for name, note in LAB_SETS.items()
        ]


def overview_html() -> str:
    """The overview table: the SMT augment and each --age look, with its code and runs."""
    rows = [
        (
            *AUGMENT_ROW,
            "data/raw/git/smt/data_augmentation/data_augmentation.py (SMT commit 20d8240c)",
        )
    ]
    rows += [
        (label, what, runs, "train/degrade.py" if m != "none" else "-") for m, (label, what, runs) in MODES.items()
    ]
    head = "<tr><th>look</th><th>what it does</th><th>runs (data, steps): OMR-NED</th><th>code</th></tr>"
    body = "".join("<tr>" + "".join(f"<td>{html.escape(x)}</td>" for x in row) + "</tr>" for row in rows)
    return f"<table>{head}{body}</table>"


HERO_V2, HERO_OLD = "hero1.musvitcombo.s0", ["hero1.musvitplus.s0", "hero1.musvitplus.s1", "hero1.musvitplus.s2"]
EVAL_SETS = {
    "olimpic-scanned": "OLiMPiC scanned tuning (1,396)",
    "smb-dev2": "SMB dev2 (909)",
    "olimpic-drawn": "drawn twins (1,392)",
}


def curve(run: str, eval_set: str) -> list[tuple[int, float]]:
    """(step, OMR-NED) of every scored kept weight of a run, from data/eval/results/<run>.step<N>/."""
    pts = []
    for d in (ROOT / "data" / "eval" / "results").glob(f"{run}.step*"):
        step = d.name.rsplit(".step", 1)[1]
        files = sorted(d.glob(f"{eval_set}.tuning*.json"))
        if step.isdigit() and files:
            pts.append((int(step), json.loads(files[0].read_text())["omr_ned"]))
    return sorted(pts)


def svg_curves(series: list[tuple[str, str, list]], width: int = 460, height: int = 200) -> str:
    """Line chart: series of (label, colour, [(x, y)]); y grows downward as OMR-NED falls (lower is better at the bottom)."""
    xs = [x for _, _, pts in series for x, _ in pts]
    ys = [y for _, _, pts in series for _, y in pts]
    if not xs:
        return "<p class=note>no scored checkpoints found</p>"
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)

    def sx(x: float) -> float:
        return 40 + (x - x0) / max(1, x1 - x0) * (width - 50)

    def sy(y: float) -> float:
        return 10 + (y1 - y) / max(1e-9, y1 - y0) * (height - 30)

    out = [f'<svg width="{width}" height="{height}" style="background:#fff;border:1px solid #ddd">']
    for y in (y0, (y0 + y1) / 2, y1):
        out.append(f'<text x="2" y="{sy(y) + 4:.0f}" font-size="10">{y:.3f}</text>')
    out.append(
        f'<text x="40" y="{height - 4}" font-size="10">step {x0:,}</text><text x="{width - 80}" y="{height - 4}" font-size="10">{x1:,}</text>'
    )
    for label, colour, pts in series:
        path = " ".join(f"{sx(x):.1f},{sy(y):.1f}" for x, y in pts)
        out.append(
            f'<polyline fill="none" stroke="{colour}" stroke-width="2" points="{path}"><title>{html.escape(label)}</title></polyline>'
        )
    out.append("</svg>")
    return "".join(out)


def bars(rows: list[tuple[str, float, str]], scale: float, fmt: str = "{:.3f}") -> str:
    """Horizontal bars: (label, value, note)."""
    out = ["<table class=bars>"]
    for label, v, note in rows:
        w = max(1, round(260 * v / scale))
        out.append(
            f"<tr><td>{html.escape(label)}</td><td><span style='display:inline-block;height:10px;width:{w}px;background:#444'></span> "
            f"{fmt.format(v)}</td><td class=note>{html.escape(note)}</td></tr>"
        )
    return "".join(out) + "</table>"


def median(xs: list[float]) -> float:
    xs = sorted(xs)
    return xs[len(xs) // 2] if xs else float("nan")


def evidence_html(d: Path) -> str:
    """The evidence section (--evidence): what the hero runs scored, how far each look moves a line, which v2 operations a run drew."""
    parts = ["<h2>Evidence: what --age v2 did in training</h2>"]
    parts.append(
        "<h3>1. Scores of the kept weights: v2 start against the old damage</h3><p class=note>"
        f"{HERO_V2} (red, --age v2) against {', '.join(HERO_OLD)} (grey, --age olimpic + SMT augment): same 136,749 lines, "
        "same code, start 0 has the same seed in both runs. OMR-NED, scoring code 47ede4e5; higher on the chart is better.</p><div class=row>"
    )
    for es, title in EVAL_SETS.items():
        series = [(r, "#999", curve(r, es)) for r in HERO_OLD] + [(HERO_V2, "#c22", curve(HERO_V2, es))]
        parts.append(f"<figure><figcaption>{title}</figcaption>{svg_curves(series)}</figure>")
    parts.append("</div>")
    parts.append(
        "<h3>2. Training loss</h3><p class=note>Not shown: the training logs are on the Linz cluster, which this build cannot "
        "read (asked for on issue #140).</p>"
    )
    dev = json.loads((d / "deviation.json").read_text()) if (d / "deviation.json").exists() else None
    if dev:
        looks = dev["looks"]
        parts.append(
            "<h3>3. How far a training picture moves from its clean line (1 - SSIM at model height 256)</h3><p class=note>"
            f"{len({r['line'] for r in looks})} training lines of the beat2 recipe, "
            f"{len(looks) // 3 // len({r['line'] for r in looks})} draws per look, through train_smt.load_image.</p>"
        )
        parts.append(
            bars(
                [
                    (lk, median([r["dev"] for r in looks if r["look"] == lk]), "median")
                    for lk in ("none", "olimpic", "v2")
                ],
                0.8,
            )
        )
        ops = {}
        for r in dev["ops"]:
            ops.setdefault(r["op"], []).append(r["dev"])
        parts.append(
            "<p class=note>Each v2 operation alone at its drawn sizes (median). A staff space is about 8-9 px at this height, "
            "so ink and symbol sizes of a few hundredths of a staff space are below one pixel.</p>"
        )
        parts.append(bars(sorted(((op, median(v), "") for op, v in ops.items()), key=lambda t: -t[1]), 0.8))
        keys = ["paper", "ink", "contrast", "bg_std", "sharpness", "ink_share"]
        groups = [(f"training, --age {lk}", [r for r in looks if r["look"] == lk]) for lk in ("none", "olimpic", "v2")]
        groups += [
            (f"real scans, {s}", [r for r in dev["real"] if r["set"] == s]) for s in ("olimpic-scanned", "smb-dev2")
        ]
        head = "".join(f"<th>{k}</th>" for k in keys)
        body = "".join(
            f"<tr><td>{html.escape(g)}</td>"
            + "".join(f"<td>{median([r[k] for r in rs]):.3g}</td>" for k in keys)
            + "</tr>"
            for g, rs in groups
        )
        parts.append(
            "<h3>4. Training pictures against real scans (medians at model size)</h3><p class=note>paper = 90th percentile grey, "
            "ink = 1st percentile, bg_std = spread of the paper pixels, sharpness = strongest edges / contrast, "
            f"ink_share = share of ink pixels.</p><table><tr><th></th>{head}</tr>{body}</table>"
        )
    rep_ = json.loads((d / "replay.json").read_text()) if (d / "replay.json").exists() else None
    if rep_:
        n = rep_["pictures"]
        parts.append(
            f"<h3>5. Which v2 operations {HERO_V2} drew</h3><p class=note>Replayed from the run's seed with its own "
            f"train/degrade.py (md5 39e51ec8) and train/train_smt.py: {n:,} training pictures, every "
            f"{rep_['steps']['stride']}th step from 0 to {rep_['steps']['last']:,}.</p>"
        )
        parts.append(
            bars(
                [(f"{k} operations", v / n, "") for k, v in rep_["n_ops"].items()],
                max(rep_["n_ops"].values()) / n,
                "{:.1%}",
            )
        )
        parts.append(
            bars(
                sorted(
                    ((op, rep_["freq"].get(op, 0) / n, f"chance {rep_['chances'][op]:.0%}") for op in rep_["ops"]),
                    key=lambda t: -t[1],
                ),
                1.0,
                "{:.1%}",
            )
        )
        ops = rep_["ops"]
        cells = []
        for i, a in enumerate(ops):
            for j, b in enumerate(ops):
                v = rep_["cooc"][i][j] / n
                cells.append(
                    f'<rect x="{110 + j * 14}" y="{10 + i * 14}" width="13" height="13" fill="rgb({255 - round(255 * v)},'
                    f'{255 - round(200 * v)},{255 - round(120 * v)})"><title>{a} + {b}: {v:.1%}</title></rect>'
                )
            cells.append(f'<text x="0" y="{21 + i * 14}" font-size="10">{a}</text>')
        parts.append(
            f"<p class=note>Share of pictures with both operations (hover a cell).</p><svg width='{120 + 14 * len(ops)}' "
            f"height='{20 + 14 * len(ops)}' style='background:#fff'>{''.join(cells)}</svg>"
        )
        pics = sorted((r for r in rep_["paired"] if r["look"] == "v2"), key=lambda r: r["dev"])
        old = {(r["step"], r["k"]): r for r in rep_["paired"] if r["look"] == "olimpic"}
        pick = pics[:3] + pics[len(pics) // 2 - 1 : len(pics) // 2 + 2] + pics[-3:]
        parts.append(
            "<h3>6. Real training pictures of the two runs at the same step</h3><p class=note>The lowest, middle and highest "
            "v2 deviations among the replayed pictures. Clean line, then the v2 run's picture with its operations, then the old-damage "
            "run's picture of the same line at the same step. Show-through and paper may differ from the run (worker memory, paper "
            f"files: {rep_['paper_pages']} whole pages, {rep_['paper_patches']} patches here).</p>"
        )
        for r in pick:
            pd = d / "pictures" / f"{r['step']}_{r['k']}"
            o = old.get((r["step"], r["k"]), {})
            parts.append(
                f"<p class=note>step {r['step']:,}, {html.escape(r['source'])}, {html.escape(r['id'])}<br>v2 1-SSIM {r['dev']:.3f}: "
                f"{html.escape(', '.join(r['ops']))}<br>old damage 1-SSIM {o.get('dev', float('nan')):.3f}</p>"
            )
            for name in ("clean", "v2", "olimpic"):
                img = np.asarray(Image.open(pd / f"{name}.png").convert("L")) if (pd / f"{name}.png").exists() else None
                if img is not None:
                    parts.append(f"<div class='pic fit'><img alt='{name}' src='{uri(img)}'></div>")
    return "<details open id=evidence>" + "".join(parts) + "</details>"


def main() -> None:
    ap = argparse.ArgumentParser(description="Build the local damage viewer page.")
    ap.add_argument(
        "--lab",
        action="store_true",
        help="add the lab training sets from data/datasets",
    )
    ap.add_argument("--lines", type=int, help="lines per data set (default 1 public, 3 lab)")
    ap.add_argument("--draws", type=int, help="random draws per look (default 3 public, 6 lab)")
    ap.add_argument(
        "--refs",
        type=int,
        default=4,
        help="real scanned tuning lines shown for comparison",
    )
    ap.add_argument(
        "--out",
        type=Path,
        help="default docs/damage_viewer.html, or damage_viewer_lab.html with --lab",
    )
    ap.add_argument(
        "--evidence",
        type=Path,
        help="folder with deviation.json (ops/damage_deviation.py), replay.json and pictures/ (ops/damage_replay.py)",
    )
    a = ap.parse_args()
    n_lines, draws = a.lines or (3 if a.lab else 1), a.draws or (6 if a.lab else 3)
    out = a.out or (ROOT / "damage_viewer_lab.html" if a.lab else ROOT / "docs" / "damage_viewer.html")
    facets = v2_facets() + build_facets()
    data = {
        "modes": [{"key": k, "label": lb, "what": f"{w} Runs: {r}"} for k, (lb, w, r) in MODES.items()],
        "facets": [
            {
                "key": f.key,
                "group": f.group,
                "label": f.label,
                "what": f.what,
                "levels": list(f.levels),
            }
            for f in facets
        ],
        "groups": [AS_TRAINED, V2, OLIMPIC, PAGE, SMT, NEW],
        "datasets": [],
        "refs": [],
    }
    for ds in datasets(a.lab, n_lines):
        lines = []
        for line_id, path, pad in ds["rows"]:
            print(f"{ds['name']}: {line_id}", flush=True)
            lines.append({"id": line_id, **render_line(path, pad, facets, draws)})
        data["datasets"].append({"name": ds["name"], "note": ds["note"], "lines": lines})
    for p in sorted(SAMPLE_SCAN.glob("*.png"))[: a.refs]:
        data["refs"].append({"id": p.stem, "uri": uri(T.load_image(str(p)))})
    commit = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "--short", "HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()
    stamp = f"built {datetime.date.today()} from commit {commit} by ops/damage_viewer.py; model height {T.HEIGHT} px"
    page = (
        TEMPLATE.replace("%%OVERVIEW%%", overview_html())
        .replace("%%EVIDENCE%%", evidence_html(a.evidence) if a.evidence else "")
        .replace("%%STAMP%%", html.escape(stamp))
        .replace("%%DATA%%", json.dumps(data).replace("</", "<\\/"))
    )
    out.write_text(page)
    print(f"{out}: {out.stat().st_size / 1e6:.1f} MB")


TEMPLATE = r"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><title>historical-omr: damage viewer</title>
<style>
body{font:14px/1.4 system-ui,sans-serif;margin:0;background:#f4f3ef;color:#222}
header{padding:10px 16px;background:#fff;border-bottom:1px solid #ddd;display:flex;flex-wrap:wrap;gap:6px 18px;align-items:center}
h1{font-size:16px;margin:0 8px 0 0}
button{font:inherit;border:1px solid #ccc;background:#fff;border-radius:4px;padding:2px 8px;cursor:pointer}
button.on{background:#222;color:#fff;border-color:#222}
.row{display:flex;gap:4px;align-items:center;flex-wrap:wrap}
.lab{color:#777;margin-right:2px}
#wrap{display:flex}
nav{width:230px;flex:none;padding:8px 10px;border-right:1px solid #ddd;height:calc(100vh - 60px);overflow:auto;box-sizing:border-box}
nav h3{font-size:11px;text-transform:uppercase;color:#888;margin:12px 0 4px}
nav div{padding:2px 6px;border-radius:3px;cursor:pointer}
nav div.on{background:#222;color:#fff}
main{flex:1;padding:12px 16px;min-width:0}
.pic{background:#fff;border:1px solid #ddd;overflow:auto}
.pic img{display:block}
.fit img{max-width:100%;height:auto}
#title{font-size:15px;font-weight:600;margin:0 0 4px}
#what,.note{color:#555;margin:4px 0 8px;max-width:1000px}
#grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:10px}
#grid figure{margin:0;cursor:pointer}
#grid figcaption{font-size:12px;color:#555}
#grid img{width:100%;height:auto;border:1px solid #ddd;background:#fff}
details{margin:8px 16px}
table{border-collapse:collapse;background:#fff;font-size:13px}
td,th{border:1px solid #ddd;padding:4px 6px;vertical-align:top;text-align:left}
kbd{border:1px solid #ccc;border-radius:3px;padding:0 3px;background:#fff;font-size:12px}
footer{color:#888;font-size:12px;margin:16px}
#evidence h2{font-size:15px}#evidence h3{font-size:13px;margin:14px 0 4px}
.bars td{border:none;padding:1px 6px}figure{margin:0 12px 8px 0}figcaption{font-size:12px;color:#555}
</style></head><body>
<header>
<h1>Damage viewer</h1>
<span class="row"><span class="lab">data set</span><span id="dsets" class="row"></span></span>
<span class="row"><span class="lab">line</span><span id="lines" class="row"></span></span>
<span class="row"><button id="vsingle">single</button><button id="vgrid">all side by side</button></span>
<span class="row"><button id="aug" title="a">+ SMT augment</button><button id="zoom" title="z">1:1 pixels</button></span>
<span class="lab"><kbd>←</kbd><kbd>→</kbd> facet <kbd>↑</kbd><kbd>↓</kbd> size/draw, hold <kbd>c</kbd> clean, <kbd>a</kbd> augment, <kbd>g</kbd> grid</span>
</header>
<details><summary>Overview: how the training lines are damaged</summary>
<p class="note">Order in training (train/train_smt.py load_image and batch): read the line, pad (pdmx-piano-norm only), damage
by <code>--age</code> at the stored size, resize to the model height, then the SMT augment. Every picture on this page went
through that code. OMR-NED: OLiMPiC scanned, tuning part, 1,396 lines, scoring code 47ede4e5, lower is better.</p>
%%OVERVIEW%%</details>
%%EVIDENCE%%
<div id="wrap"><nav id="nav"></nav><main>
<div id="single"><p id="title"></p><p id="what"></p><div class="row" id="levels"></div>
<p></p><div class="pic fit" id="pic"><img id="img" alt=""></div>
<p class="note" id="dsnote"></p>
<p id="reftitle" class="note"></p><div class="row"><button id="refprev">◀</button><button id="refnext">▶</button></div>
<p></p><div class="pic fit"><img id="ref" alt="real scanned line"></div></div>
<div id="grid" hidden></div>
</main></div>
<footer>%%STAMP%%. Pictures: OLiMPiC (CC BY-SA, UFAL; built from OpenScore Lieder), paper patches from the Bavarian State
Library (Public Domain Mark).</footer>
<script id="data" type="application/json">%%DATA%%</script>
<script>
const D = JSON.parse(document.getElementById('data').textContent);
const facets = D.modes.map(m => ({key: m.key, group: D.groups[0], label: m.label, what: m.what, mode: true}))
  .concat(D.facets);
const S = {ds: 0, line: 0, f: 0, lv: 0, aug: true, grid: false, ref: 0, clean: false, zoom: false};
const $ = id => document.getElementById(id);
const line = () => D.datasets[S.ds].lines[S.line];
function pics(f) { const l = line(); return f.mode && S.aug ? l.aug[f.key] : l.img[f.key]; }
function levelName(f, i) { return f.mode ? (f.key === 'none' && !S.aug ? 'clean' : 'draw ' + (i + 1)) : f.levels[i]; }
function btn(text, on, click) { const b = document.createElement('button'); b.textContent = text; b.className = on ? 'on' : ''; b.onclick = click; return b; }
function draw() {
  $('dsets').replaceChildren(...D.datasets.map((d, i) => btn(d.name, i === S.ds, () => { S.ds = i; S.line = 0; draw(); })));
  $('lines').replaceChildren(...D.datasets[S.ds].lines.map((l, i) => { const b = btn(String(i + 1), i === S.line, () => { S.line = i; draw(); }); b.title = l.id; return b; }));
  const nav = [];
  for (const g of D.groups) {
    const fs = facets.map((f, i) => [f, i]).filter(([f]) => f.group === g);
    if (!fs.length) continue;
    const h = document.createElement('h3'); h.textContent = g; nav.push(h);
    for (const [f, i] of fs) { const d = document.createElement('div'); d.textContent = f.label; d.className = i === S.f ? 'on' : ''; d.onclick = () => { S.f = i; S.grid = false; draw(); }; nav.push(d); }
  }
  $('nav').replaceChildren(...nav);
  $('vsingle').className = S.grid ? '' : 'on'; $('vgrid').className = S.grid ? 'on' : '';
  $('aug').className = S.aug ? 'on' : ''; $('zoom').className = S.zoom ? 'on' : '';
  $('single').hidden = S.grid; $('grid').hidden = !S.grid;
  document.querySelectorAll('.pic').forEach(p => p.classList.toggle('fit', !S.zoom));
  const ds = D.datasets[S.ds];
  if (S.grid) {
    $('grid').replaceChildren(...facets.map((f, i) => {
      const p = pics(f), k = Math.min(S.lv, p.length - 1), fig = document.createElement('figure');
      const im = document.createElement('img'); im.src = p[k]; const cap = document.createElement('figcaption');
      cap.textContent = f.label + ' · ' + levelName(f, k) + (f.mode ? '' : ' · ' + f.group);
      fig.append(im, cap); fig.onclick = () => { S.f = i; S.lv = k; S.grid = false; draw(); }; return fig;
    }));
    return;
  }
  const f = facets[S.f], p = pics(f); S.lv = Math.min(S.lv, p.length - 1);
  $('title').textContent = S.clean ? 'clean line (c held)' : f.label + ' · ' + levelName(f, S.lv) + (f.mode ? (f.key === 'v2' ? ' · as the model saw it (v2 has no SMT augment)' : S.aug ? ' · with SMT augment, as the model saw it' : ' · damage only') : '');
  $('what').textContent = f.what;
  $('levels').replaceChildren(...p.map((_, i) => btn(levelName(f, i), i === S.lv, () => { S.lv = i; draw(); })));
  $('img').src = S.clean ? line().clean : p[S.lv];
  $('dsnote').textContent = ds.name + ', line ' + (S.line + 1) + ' (' + line().id + '): ' + ds.note;
  if (D.refs.length) { const r = D.refs[S.ref]; $('ref').src = r.uri; $('reftitle').textContent = 'For comparison: a real scanned line, OLiMPiC scanned tuning part, as the model sees it (' + r.id + ', ' + (S.ref + 1) + ' of ' + D.refs.length + ').'; }
}
$('vsingle').onclick = () => { S.grid = false; draw(); }; $('vgrid').onclick = () => { S.grid = true; draw(); };
$('aug').onclick = () => { S.aug = !S.aug; draw(); }; $('zoom').onclick = () => { S.zoom = !S.zoom; draw(); };
$('refprev').onclick = () => { S.ref = (S.ref + D.refs.length - 1) % D.refs.length; draw(); };
$('refnext').onclick = () => { S.ref = (S.ref + 1) % D.refs.length; draw(); };
document.addEventListener('keydown', e => {
  const n = pics(facets[S.f]).length, k = e.key;
  if (k === 'ArrowRight' || k === 'ArrowLeft') { S.f = (S.f + (k === 'ArrowRight' ? 1 : facets.length - 1)) % facets.length; S.lv = 0; }
  else if (k === 'ArrowDown' || k === 'ArrowUp') S.lv = (S.lv + (k === 'ArrowDown' ? 1 : n - 1)) % n;
  else if (k === 'c') { if (S.clean) return; S.clean = true; }
  else if (k === 'a') S.aug = !S.aug; else if (k === 'g') S.grid = !S.grid; else if (k === 'z') S.zoom = !S.zoom;
  else return;
  e.preventDefault(); draw();
});
document.addEventListener('keyup', e => { if (e.key === 'c') { S.clean = false; draw(); } });
draw();
</script></body></html>
"""

if __name__ == "__main__":
    main()
