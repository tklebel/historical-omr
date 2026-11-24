"""T0 (docs/reviews/t0_cut_prereg_1124.md): cut a long line image at one barline and build the arm images.
Images are taken after train_smt.load_image (height 256). Constants: ops/t0_constants.json (copy in data/t0/work/constants.json) (tuned on 20 short lines, then frozen).
Arm C = [strip][full line]; arm K1 = line up to and including the barline run; arm K2 = [strip][line after the barline run].
usage: .venv-gpu/bin/python ops/t0_cut.py overlays   (20 tuning lines -> data/t0/work/overlays/)
       .venv-gpu/bin/python ops/t0_cut.py build      (464 lines -> data/t0/images/{C,K1,K2}/, data/t0/work/cuts.tsv)"""
import json
import sys
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train")]
T0 = ROOT / "data" / "t0"


def constants() -> dict:
    return json.loads((ROOT / "ops" / "t0_constants.json").read_text())   # copy: data/t0/work/constants.json (data/ is not in git)


def staff_bands(img: np.ndarray, row_cover: float, ink_below: int) -> list[tuple[int, int]]:
    """Rows between first and last staff line of every staff, from the horizontal ink projection. Ink is first opened with a 1x21 px
    horizontal kernel (keeps long horizontal strokes, so a slightly tilted scan still gives sharp peaks). A row is a staff-line row when its
    projection is at least row_cover times the largest one; adjacent rows merge into one line; lines are grouped into staves where the
    spacing jumps above 2.2x the median gap, and a group needs at least 4 lines."""
    ink = cv2.morphologyEx((img < ink_below).astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, 21), np.uint8))
    share = ink.mean(1)
    rows = np.flatnonzero(share >= row_cover * share.max())
    if len(rows) < 4:
        return []
    lines = [g.mean() for g in np.split(rows, np.flatnonzero(np.diff(rows) > 1) + 1)]
    if len(lines) < 4:
        return []
    gap = float(np.median(np.diff(lines)))
    staves = [g for g in np.split(lines, np.flatnonzero(np.diff(lines) > 2.2 * gap) + 1) if len(g) >= 4]
    return [(int(round(s[0])), int(round(s[-1]))) for s in staves]


def find_cut(img: np.ndarray, c: dict) -> tuple[int, int] | None:
    """(x0, x1) of the barline run (x1 exclusive) nearest the middle among runs of width <= c['bar_max_px'] whose ink covers at least
    c['bar_cover'] of the band in every band, with x between c['win_lo'] and c['win_hi'] of the width; None if there is none."""
    bands = staff_bands(img, c["row_cover"], c["ink_below"])
    if not bands:
        return None
    ink = img < c["ink_below"]
    ok = np.ones(img.shape[1], bool)
    for top, bot in bands:
        ok &= ink[top:bot + 1].mean(0) >= c["bar_cover"]
    runs = [r for r in np.split(np.flatnonzero(ok), np.flatnonzero(np.diff(np.flatnonzero(ok)) > 1) + 1) if len(r)]
    w = img.shape[1]
    runs = [(int(r[0]), int(r[-1]) + 1) for r in runs if len(r) <= c["bar_max_px"] and c["win_lo"] * w <= (r[0] + r[-1]) / 2 <= c["win_hi"] * w]
    return min(runs, key=lambda r: abs((r[0] + r[1]) / 2 - w / 2)) if runs else None


def arms(img: np.ndarray, cut, c: dict):
    strip = img[:, :c["strip_px"]]
    C = np.hstack([strip, img])
    if cut is None:
        return C, None, None
    return C, img[:, :cut[1]], np.hstack([strip, img[:, cut[1]:]])


def manifest() -> dict:
    return {json.loads(l)["page_id"]: json.loads(l)["image"] for l in open(ROOT / "data/eval/olimpic-scanned/manifest.jsonl")}


def overlay(img, cut, c, bands):
    o = cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)
    cv2.rectangle(o, (0, 0), (c["strip_px"], img.shape[0] - 1), (0, 160, 0), 1)
    for top, bot in bands:
        cv2.line(o, (0, top), (12, top), (255, 0, 0), 1)
        cv2.line(o, (0, bot), (12, bot), (255, 0, 0), 1)
    if cut:
        cv2.rectangle(o, (cut[0], 0), (cut[1] - 1, img.shape[0] - 1), (0, 0, 255), 1)
    w = img.shape[1]
    cv2.line(o, (int(c["win_lo"] * w), 250), (int(c["win_hi"] * w), 250), (0, 160, 255), 2)
    return o


if __name__ == "__main__":
    from train.train_smt import load_image
    c, paths, cmd = constants(), manifest(), sys.argv[1]
    if cmd == "overlays":
        for i in (T0 / "work" / "lines20.txt").read_text().split():
            img = load_image(paths[i])
            cut = find_cut(img, c)
            cv2.imwrite(str(T0 / "work" / "overlays" / f"{i}.png"), overlay(img, cut, c, staff_bands(img, c["row_cover"], c["ink_below"])))
            print(i, img.shape, cut, len(staff_bands(img, c["row_cover"], c["ink_below"])))
    else:
        for a in ("C", "K1", "K2"):
            (T0 / "images" / a).mkdir(parents=True, exist_ok=True)
        out = ["page_id\tcut_x\tfound"]
        for i in (T0 / "work" / "lines464.txt").read_text().split():
            img = load_image(paths[i])
            cut = find_cut(img, c)
            for a, im in zip(("C", "K1", "K2"), arms(img, cut, c)):
                if im is not None:
                    cv2.imwrite(str(T0 / "images" / a / f"{i}.png"), im)
            out.append(f"{i}\t{cut[1] if cut else ''}\t{'yes' if cut else 'no'}")
        tmp = T0 / "work" / "cuts.tsv.tmp"
        tmp.write_text("\n".join(out) + "\n")
        tmp.replace(T0 / "work" / "cuts.tsv")
        print(sum(l.endswith("yes") for l in out), "of", len(out) - 1, "cut found")
