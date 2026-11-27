"""T175 copy of firewall/embed_check.py (that file is not edited). G6 embedding key on the scan pool: for every page of data/pools/scans.jsonl, the eval page image (any set in
data/eval/*/manifest.jsonl) with the highest cosine similarity under firewall.embed (resnet18, 512-d, L2-normalised).

Embeddings are cached as shards data/firewall/emb/<n>.npy + <n>.sha.txt (float16, one row per store sha), so a rerun
embeds only new pages. Output: data/firewall/scan_vs_eval_emb.jsonl {library, item_id, page_index, sha, cos,
eval_set, eval_page}, written atomically. Calibration and threshold: see STATE.md / firewall/AGENTS.md.

usage: python firewall/embed_check.py [workers]
"""
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from ingest import store  # noqa: E402

CACHE = store.ROOT / "firewall" / "emb"
OUT = store.ROOT / "firewall" / "scan_vs_eval_emb_t175.jsonl"   # new file: the 10-13 output stays


def _init():
    import torch
    torch.set_num_threads(4)


def embed_file(path) -> np.ndarray:
    from firewall.embed import embed
    with Image.open(path) as img:
        return np.asarray(embed(img), dtype=np.float32)


def _embed_sha(sha):
    return sha, embed_file(store.path_for(sha)).astype(np.float16)


def load_cache() -> dict[str, np.ndarray]:
    out = {}
    for f in sorted(CACHE.glob("*.npy")):
        shas = f.with_suffix(".sha.txt").read_text().split()
        for sha, v in zip(shas, np.load(f)):
            out[sha] = v
    return out


def save_shard(rows: list[tuple[str, np.ndarray]]):
    CACHE.mkdir(parents=True, exist_ok=True)
    n = len(list(CACHE.glob("*.npy")))
    tmp = CACHE / f".{n}.npy"
    np.save(tmp, np.stack([v for _, v in rows]))
    (CACHE / f"{n}.sha.txt").write_text("\n".join(s for s, _ in rows) + "\n")
    os.replace(tmp, CACHE / f"{n}.npy")   # the .npy appears last: a shard without it is ignored and redone


def nearest(pool: np.ndarray, ev: np.ndarray, chunk: int = 4096) -> tuple[np.ndarray, np.ndarray]:
    """Highest cosine (rows are unit vectors) per pool row and the index of that eval row."""
    ev = ev.astype(np.float32)
    best, arg = np.empty(len(pool), dtype=np.float32), np.empty(len(pool), dtype=np.int64)
    for s in range(0, len(pool), chunk):
        c = pool[s:s + chunk].astype(np.float32) @ ev.T
        best[s:s + chunk], arg[s:s + chunk] = c.max(1), c.argmax(1)
    return best, arg


def main(workers: int = 8):
    rows = [json.loads(line) for line in (store.ROOT / "pools" / "scans.jsonl").read_text().splitlines()]
    cached = load_cache()
    todo = sorted({r["sha"] for r in rows} - set(cached))
    print(f"pool pages {len(rows)}, cached {len(cached)}, to embed {len(todo)}", flush=True)
    with Pool(workers, initializer=_init) as pool:
        for s in range(0, len(todo), 2000):
            shard = pool.map(_embed_sha, todo[s:s + 2000], chunksize=16)
            save_shard(shard)
            cached.update(shard)
            print(f"embedded {s + len(shard)}/{len(todo)}", flush=True)
        evals, seen = [], set()   # T175: eval AND calibration manifests, de-duplicated by image path (3,644 images, prereg docs/reviews/scan_pool_embed_check_prereg_1124.md)
        for m in sorted((store.ROOT / "eval").glob("*/manifest.jsonl")) + sorted((store.ROOT / "calibration").glob("*/manifest.jsonl")):
            for line in m.read_text().splitlines():
                e = json.loads(line)
                if e["image"] in seen:
                    continue
                seen.add(e["image"])
                evals.append((m.parent.name, e["page_id"], e["image"]))
        assert len(evals) == 3644, len(evals)   # the number written in the prereg
        ev = np.stack(pool.map(embed_file, [e[2] for e in evals]))
    best, arg = nearest(np.stack([cached[r["sha"]] for r in rows]), ev)
    tmp = OUT.with_name(f".{OUT.name}.tmp")
    with open(tmp, "w") as f:
        for r, c, a in zip(rows, best, arg):
            f.write(json.dumps({"library": r["library"], "item_id": r["item_id"], "page_index": r["page_index"],
                                "sha": r["sha"], "cos": round(float(c), 4), "eval_set": evals[a][0],
                                "eval_page": evals[a][1]}) + "\n")
    os.replace(tmp, OUT)
    print("nearest-eval cosine quantiles", {q: round(float(np.quantile(best, q)), 4) for q in (0.5, 0.9, 0.99, 0.999, 1.0)},
          flush=True)


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
