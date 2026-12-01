"""Replay the damage of two hero runs from their seeds: hero1.musvitcombo.s0 (--age v2) and hero1.musvitplus.s0 (--age olimpic
plus the SMT augment). Both use seed 0, the same 136,749 lines (data_ids_sha below) and the same code, so a step shows both runs
the same 16 lines with different damage. The run's own train/degrade.py (commit cf4ceb9) is imported from $RUN_DEGRADE_DIR.

Part A: which v2 operations each training picture drew (plans only, every STRIDE-th step up to LAST_STEP).
Part B: the actual training pictures of both runs at PICTURE_STEPS steps, against the clean line (1 - SSIM at model size).
usage (repository root, data/ linked): OMP_NUM_THREADS=1 RUN_DEGRADE_DIR=<dir with the run's degrade.py> python ops/damage_replay.py <out_dir>
"""

import hashlib
import json
import os
import sys
from collections import Counter
from multiprocessing import Pool
from pathlib import Path
from unittest import mock

sys.path.insert(0, "train")
sys.path.insert(0, os.environ["RUN_DEGRADE_DIR"])
import cv2
import degrade as D
import numpy as np
import train_smt as T
from skimage.metrics import structural_similarity

RECIPE = "olimpic-synthetic-lmxplus:8219,rendered-plus-verovio-lmx:64090,rendered-plus-musescore-lmx:64440"
N, BS, SEED = 136749, 16, 0
DATA_SHA = "3a5c075f716c43cb51eb88b57bb4867768e6cab2ff17b44d6504b5626a3c5dbc"
STRIDE, LAST_STEP, PICTURE_STEPS = 7, 320000, 24
WORKERS = int(os.environ.get("REPLAY_WORKERS", "32"))
W2I = {"<pad>": 0, "<bos>": 1, "<eos>": 2, "<unk>": 3}
OPS = list(D.V2)
ROWS: list = []


def readable(p: str) -> str:
    return (
        p if os.access(p, os.R_OK) else str(T.DATASETS / p.split("/datasets/", 1)[-1])
    )


def batch_rows(step: int) -> list[int]:
    epoch, pos = divmod(step, N // BS)
    return list(
        np.random.default_rng([SEED, epoch]).permutation(N)[pos * BS : (pos + 1) * BS]
    )


def plans(steps: list[int]) -> dict:
    sb = T.StepBatches(ROWS, W2I, SEED, BS, ("v2", 1.0), "lmxplus")
    dummy = np.full((40, 200), 255, np.uint8)
    rec: list = []

    def recorder(img, rng, plan=None):
        rec.append(D.draw_v2(rng))
        return img

    n_ops, freq, cooc = Counter(), Counter(), np.zeros((len(OPS), len(OPS)), np.int64)
    by_source, sizes, pictures = (
        Counter(),
        {op: {k: [] for k in D.V2[op][1]} for op in OPS},
        0,
    )
    with (
        mock.patch.object(D, "degrade_v2", recorder),
        mock.patch.object(T.cv2, "imread", lambda p, f=None: dummy),
    ):
        for s in steps:
            rec.clear()
            sb[s]
            assert len(rec) == BS
            for i, plan in zip(batch_rows(s), rec, strict=True):
                pictures += 1
                n_ops[len(plan)] += 1
                src = ROWS[i]["source"]
                by_source[(src, "pictures")] += 1
                idx = [OPS.index(op) for op in plan]
                for a in idx:
                    cooc[a, idx] += 1
                for op, sz in plan.items():
                    freq[op] += 1
                    by_source[(src, op)] += 1
                    if pictures % 20 == 0:
                        for k, v in sz.items():
                            sizes[op][k].append(round(v, 4))
    return {
        "pictures": pictures,
        "n_ops": dict(n_ops),
        "freq": dict(freq),
        "cooc": cooc.tolist(),
        "by_source": {f"{a}|{b}": c for (a, b), c in by_source.items()},
        "sizes": sizes,
    }


def stats(g: np.ndarray) -> dict:
    g = g.astype(np.float32)
    paper, ink = float(np.percentile(g, 90)), float(np.percentile(g, 1))
    mid = (paper + ink) / 2
    bg = g[g > mid]
    return {
        "paper": paper,
        "ink": ink,
        "contrast": paper - ink,
        "bg_std": float(bg.std()) if bg.size else 0.0,
        "ink_share": float((g < mid).mean()),
    }


def pictures(step: int) -> list[dict]:
    out, idx = [], batch_rows(step)
    for age in ("v2", "olimpic"):
        sb = T.StepBatches(ROWS, W2I, SEED, BS, (age, 1.0), "lmxplus")
        widths, plans_seen = [], []
        real_load, real_v2 = T.load_image, D.degrade_v2

        def load(path, pad=1.0, a=("none", 0.0), real_load=real_load, widths=widths):
            img = real_load(readable(path), pad, a)
            widths.append(img.shape[1])
            return img

        def v2(img, rng, plan=None, real_v2=real_v2, plans_seen=plans_seen):
            p = D.draw_v2(rng)
            plans_seen.append(sorted(p))
            return real_v2(img, rng, p)

        with (
            mock.patch.object(T, "load_image", load),
            mock.patch.object(D, "degrade_v2", v2),
        ):
            x, _, _ = sb[step]
        for k, i in enumerate(idx):
            r = ROWS[i]
            clean = real_load(readable(r["image"]), T.STAFF_PAD.get(r["source"], 1.0))
            pic = (
                (x[k, 0, :, : widths[k]].numpy() * 255)
                .round()
                .clip(0, 255)
                .astype(np.uint8)
            )
            cmp = (
                cv2.resize(pic, clean.shape[::-1], interpolation=cv2.INTER_AREA)
                if pic.shape != clean.shape
                else pic
            )
            ssim = structural_similarity(clean, cmp, data_range=255)
            assert isinstance(ssim, float)
            rec = {
                "step": step,
                "k": k,
                "id": r["id"],
                "source": r["source"],
                "look": age,
                "dev": 1.0 - ssim,
                **stats(pic),
            }
            if age == "v2":
                rec["ops"] = plans_seen[k]
            out.append(rec)
            d = OUT / "pictures" / f"{step}_{k}"
            d.mkdir(parents=True, exist_ok=True)
            cv2.imwrite(str(d / f"{age}.png"), pic)
            if age == "v2":
                cv2.imwrite(str(d / "clean.png"), clean)
    return out


OUT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")


def one_thread() -> None:
    cv2.setNumThreads(1)
    T.torch.set_num_threads(1)


def main():
    global ROWS
    OUT.mkdir(parents=True, exist_ok=True)
    rows = T.select(RECIPE, N)
    sha = hashlib.sha256("\n".join(r["id"] for r in rows).encode()).hexdigest()
    assert sha == DATA_SHA, f"rows differ from the runs: {sha}"
    ROWS = rows
    print(
        "degrade.py:",
        D.__file__,
        f"{len(rows)} rows, sha matches the manifests",
        flush=True,
    )
    steps = list(range(0, LAST_STEP, STRIDE))
    chunks = [steps[i::WORKERS] for i in range(WORKERS)]
    pic_steps = [int(s) for s in np.linspace(1000, 287000, PICTURE_STEPS)]
    with Pool(WORKERS, initializer=one_thread) as pool:
        parts = pool.map(plans, chunks)
        pics = [p for ps in pool.map(pictures, pic_steps) for p in ps]
    agg = {
        "pictures": 0,
        "n_ops": Counter(),
        "freq": Counter(),
        "cooc": np.zeros((len(OPS), len(OPS)), np.int64),
        "by_source": Counter(),
        "sizes": {op: {k: [] for k in D.V2[op][1]} for op in OPS},
    }
    for p in parts:
        agg["pictures"] += p["pictures"]
        agg["n_ops"].update({int(k): v for k, v in p["n_ops"].items()})
        agg["freq"].update(p["freq"])
        agg["cooc"] += np.array(p["cooc"])
        agg["by_source"].update(p["by_source"])
        for op in OPS:
            for k in agg["sizes"][op]:
                agg["sizes"][op][k] += p["sizes"][op][k]
    res = {
        "ops": OPS,
        "chances": {op: D.V2[op][0] for op in OPS},
        "ranges": {op: D.V2[op][1] for op in OPS},
        "steps": {"first": 0, "last": LAST_STEP, "stride": STRIDE},
        "pictures": agg["pictures"],
        "n_ops": dict(sorted(agg["n_ops"].items())),
        "freq": dict(agg["freq"]),
        "cooc": agg["cooc"].tolist(),
        "by_source": dict(agg["by_source"]),
        "sizes": agg["sizes"],
        "paired": pics,
        "paper_pages": len(D.paper_sources()[0]),
        "paper_patches": len(D.paper_sources()[1]),
    }
    (OUT / "replay.json").write_text(json.dumps(res))
    print(
        f"{res['pictures']} v2 plans replayed; {len(pics)} paired pictures; paper pages {res['paper_pages']}, patches {res['paper_patches']}"
    )


if __name__ == "__main__":
    main()
