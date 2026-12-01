"""How far each training look moves a line from its clean picture, and how training pictures compare with real scans.

Every picture is what the model sees: train_smt.load_image (pad, damage, resize to height 256), plus the SMT augment for the
looks that train with it (none, olimpic). Run from a repository checkout with data/ linked. Writes a JSON file and a text report.
usage: OMP_NUM_THREADS=1 python ops/damage_deviation.py <out_dir> [n_lines] [draws] [workers]   (then ops/damage_viewer.py --evidence <out_dir>)
"""

import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path
from unittest import mock

import cv2
import numpy as np
from skimage.metrics import structural_similarity

sys.path.insert(0, "train")
import degrade as D
import train_smt as T

OUT = Path(sys.argv[1])
N_LINES = int(sys.argv[2]) if len(sys.argv) > 2 else 120
DRAWS = int(sys.argv[3]) if len(sys.argv) > 3 else 16
WORKERS = int(sys.argv[4]) if len(sys.argv) > 4 else 64
N_REAL = 300
STATS = ["paper", "ink", "contrast", "bg_std", "sharpness", "ink_share"]


def stats(g: np.ndarray) -> dict:
    g = g.astype(np.float32)
    paper, ink = float(np.percentile(g, 90)), float(np.percentile(g, 1))
    mid = (paper + ink) / 2
    bg = g[g > mid]
    gx, gy = cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1)
    mag = np.hypot(gx, gy).ravel()
    top = np.sort(mag)[-max(1, mag.size // 100) :]
    return {
        "paper": paper,
        "ink": ink,
        "contrast": paper - ink,
        "bg_std": float(bg.std()) if bg.size else 0.0,
        "sharpness": float(top.mean()) / max(paper - ink, 1.0),
        "ink_share": float((g < mid).mean()),
    }


def as_u8(x) -> np.ndarray:
    return (
        x
        if isinstance(x, np.ndarray)
        else (x[0].numpy() * 255).round().clip(0, 255).astype(np.uint8)
    )


def deviation(clean: np.ndarray, img: np.ndarray) -> float:
    if img.shape != clean.shape:
        img = cv2.resize(img, clean.shape[::-1], interpolation=cv2.INTER_AREA)
    return 1.0 - float(structural_similarity(clean, img, data_range=255))


def look(job):
    i, path, pad, mode, k = job
    np.random.seed((1_000_003 * i + k) % 2**32)
    clean = T.load_image(path, pad)
    img = T.load_image(path, pad, (mode, 1.0)) if mode != "none" else clean
    if mode != "v2":
        img = as_u8(T.augment(img))
    return {"line": i, "look": mode, "dev": deviation(clean, img), **stats(img)}


def one_op(job):
    i, path, pad, op, k = job
    rng_seed = (7_000_003 * i + 101 * k + list(D.V2).index(op)) % 2**32
    np.random.seed(rng_seed)
    clean = T.load_image(path, pad)
    off = dict.fromkeys(D.V2)
    def damage(im, rng, share, m):
        return D.degrade_v2(im, rng, D.draw_v2(rng, off | {op: {}}))
    with mock.patch.object(T, "maybe_degrade", damage):
        img = T.load_image(path, pad, ("v2", 1.0))
    return {"line": i, "op": op, "dev": deviation(clean, img), **stats(img)}


def plan_stats(seed):
    p = D.draw_v2(np.random.default_rng(seed))
    return sorted(p)


def real(job):
    name, path = job
    return {"set": name, **stats(T.load_image(path))}


def readable(p: str) -> str:
    return p if os.access(p, os.R_OK) else str(T.DATASETS / p.split("/datasets/", 1)[-1])


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    ex = T.excluded
    T.excluded = lambda src: ex(
        src if (T.DATASETS / src / "leak_check.json").exists() else src + "-lmx"
    )
    rows = T.select("olimpic-synthetic-lmx:1,rendered-128k-lmx:1", 16000)
    pick = np.random.default_rng(0).permutation(len(rows))[:N_LINES]
    lines = [
        (int(j), readable(rows[j]["image"]), T.STAFF_PAD.get(rows[j]["source"], 1.0))
        for j in pick
    ]
    looks = [
        (i, p, pad, mode, k)
        for i, p, pad in lines
        for mode in ("none", "olimpic", "v2")
        for k in range(DRAWS)
    ]
    ops = [(i, p, pad, op, k) for i, p, pad in lines for op in D.V2 for k in range(2)]
    reals = []
    for name, man in (
        ("olimpic-scanned", "eval/olimpic-scanned/manifest.jsonl"),
        ("smb-dev2", "eval/smb-dev2/manifest.jsonl"),
    ):
        ms = [json.loads(x) for x in (T.ROOT / "data" / man).read_text().splitlines()]
        ms = [m for m in ms if m.get("tier", "tuning") == "tuning"]
        ms = [ms[j] for j in np.random.default_rng(1).permutation(len(ms))[:N_REAL]]
        reals += [(name, readable(m["image"])) for m in ms]
    with Pool(WORKERS) as pool:
        res = {
            "looks": pool.map(look, looks, chunksize=4),
            "ops": pool.map(one_op, ops, chunksize=4),
            "real": pool.map(real, reals, chunksize=4),
            "plans": pool.map(plan_stats, range(20000), chunksize=200),
        }
    (OUT / "deviation.json").write_text(json.dumps(res))
    print(
        f"{len(lines)} lines, {DRAWS} draws per look, {len(res['ops'])} single-operation pictures, {len(res['real'])} real scans"
    )


if __name__ == "__main__":
    main()
