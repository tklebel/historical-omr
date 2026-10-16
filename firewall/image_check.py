"""G6 image key on the scan pool: the nearest eval page image (any set in data/eval/*/manifest.jsonl) for every page of
data/pools/scans.jsonl, by firewall.keys.image_hashes (pHash of the page and two centre crops; distance = smallest
Hamming distance over crop pairs, as keys.hash_distance).

Pool hashes are cached in data/firewall/phash.jsonl (one row per store sha, append-only, so a rerun hashes only new
pages). Output: data/firewall/scan_vs_eval.jsonl, one row per pool page {library, item_id, page_index, sha, dist,
eval_set, eval_page}, written atomically.

usage: python firewall/image_check.py [workers]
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
from firewall.keys import image_hashes  # noqa: E402
from ingest import store  # noqa: E402

CACHE = store.ROOT / "firewall" / "phash.jsonl"
OUT = store.ROOT / "firewall" / "scan_vs_eval.jsonl"
# Real scans, measured 2026-10-12: the 5 MusiCorpus OmniOMR test pages we hold as MZK downloads (same scan, rescaled to
# 1500 px) are 2-8 from their copy; the nearest of 41,155 unrelated pool pages is 18 (blank pages are near everything).
# keys.IMG_THRESHOLD (60) was set on synthetic renders and flags 5,514 real pages, all looked at were false.
# A different scan of the same page is NOT covered by this threshold; that needs the embedding key.
REAL_SCAN_THRESHOLD = 12


def hash_file(path) -> list[str]:
    with Image.open(path) as img:
        return [str(h) for h in image_hashes(img)]


def _hash_sha(sha):
    return sha, hash_file(store.path_for(sha))


def bits(hex_hashes: list[list[str]]) -> np.ndarray:
    """(n, 3, 256) bool from hex pHashes."""
    return np.array([[np.unpackbits(np.frombuffer(bytes.fromhex(h), dtype=np.uint8)) for h in hs] for hs in hex_hashes],
                    dtype=bool)


def nearest(pool: np.ndarray, ev: np.ndarray, chunk: int = 512) -> tuple[np.ndarray, np.ndarray]:
    """For each pool row, the smallest distance over all eval rows and crop pairs, and that eval row's index."""
    evf = ev.reshape(-1, 256).astype(np.int16)                   # (m*3, 256)
    dist, arg = np.empty(len(pool), dtype=np.int16), np.empty(len(pool), dtype=np.int64)
    for s in range(0, len(pool), chunk):
        p = pool[s:s + chunk].reshape(-1, 256).astype(np.int16)  # (c*3, 256)
        # Hamming = ones(p) + ones(e) - 2 * overlap
        d = p.sum(1)[:, None] + evf.sum(1)[None, :] - 2 * (p @ evf.T)
        d = d.reshape(-1, 3, len(ev), 3).min(axis=(1, 3))        # (c, m)
        dist[s:s + chunk], arg[s:s + chunk] = d.min(1), d.argmin(1)
    return dist, arg


def main(workers: int = 16):
    rows = [json.loads(line) for line in (store.ROOT / "pools" / "scans.jsonl").read_text().splitlines()]
    cached = {}
    if CACHE.exists():
        for line in CACHE.read_text().splitlines():
            r = json.loads(line)
            cached[r["sha"]] = r["hashes"]
    todo = sorted({r["sha"] for r in rows} - set(cached))
    print(f"pool pages {len(rows)}, cached hashes {len(cached)}, to hash {len(todo)}", flush=True)
    CACHE.parent.mkdir(parents=True, exist_ok=True)
    with Pool(workers) as pool, open(CACHE, "a") as f:
        for i, (sha, hs) in enumerate(pool.imap_unordered(_hash_sha, todo, chunksize=32)):
            f.write(json.dumps({"sha": sha, "hashes": hs}) + "\n")
            cached[sha] = hs
            if i % 5000 == 0:
                print(f"hashed {i}/{len(todo)}", flush=True)

    evals = []
    for m in sorted(p for k in ("eval", "calibration") for p in (store.ROOT / k).glob("*/manifest.jsonl")):
        for line in m.read_text().splitlines():
            e = json.loads(line)
            evals.append((m.parent.name, e["page_id"], e["image"]))
    with Pool(workers) as pool:
        ev_hashes = pool.map(hash_file, [e[2] for e in evals])
    print(f"eval pages {len(evals)} from {len({e[0] for e in evals})} sets", flush=True)

    dist, arg = nearest(bits([cached[r["sha"]] for r in rows]), bits(ev_hashes))
    tmp = OUT.with_name(f".{OUT.name}.tmp")
    with open(tmp, "w") as f:
        for r, d, a in zip(rows, dist, arg):
            f.write(json.dumps({"library": r["library"], "item_id": r["item_id"], "page_index": r["page_index"],
                                "sha": r["sha"], "dist": int(d), "eval_set": evals[a][0], "eval_page": evals[a][1]}) + "\n")
    os.replace(tmp, OUT)
    hist = np.histogram(dist, bins=[0, 20, 40, 60, 82, 100, 120, 257])
    print("nearest-eval distance histogram", dict(zip([f"{a}-{b - 1}" for a, b in zip(hist[1], hist[1][1:])],
                                                      hist[0].tolist())), flush=True)
    hits = int((dist <= REAL_SCAN_THRESHOLD).sum())
    print(f"pool pages within {REAL_SCAN_THRESHOLD} of an eval page: {hits}", flush=True)
    return hits


if __name__ == "__main__":
    sys.exit(1 if main(int(sys.argv[1]) if len(sys.argv) > 1 else 16) else 0)
