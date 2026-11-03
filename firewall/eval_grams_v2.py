"""v2 eval fingerprints (G6 rebuild, 2026-11-03). Unlike eval_grams.py (left untouched: hel training imports it) this covers
EVERY directory under data/eval/ and data/calibration/ that has a manifest.jsonl (CollabScore was missing from v1), and keeps
three n-gram variants per answer so that voice order does not hide a copy:
  part   = per-part line in document order (top note of each chord)       [what v1 had]
  flat   = per-part line in onset order (voices of a part interleaved)
  merged = every pitch of the whole score sorted by (onset, pitch), chords expanded
plus the ordered gram sequence of each line for the short-page run rule. Cache: data/firewall/eval_grams_v2.json
  {"files": {sha: {"part": [...], "flat": [...], "merged": [...], "seqs": [[...grams in order...], ...]}},
   "pages": {"<set>/<page_id>": sha}}   (answers shared by two manifests, e.g. OLiMPiC eval and calibration, are stored once)
usage: python firewall/eval_grams_v2.py [workers]      build / refresh
       python firewall/eval_grams_v2.py --verify [cache]  exit 1 if a manifest page on disk has no key in the cache
"""
import hashlib
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.keys import SYM_N  # noqa: E402

CACHE = ROOT / "data" / "firewall" / "eval_grams_v2.json"
KINDS = ("eval", "calibration")


def grams_of(line, n=SYM_N):
    iv = [b - a for a, b in zip(line, line[1:])]
    return [tuple(iv[i:i + n]) for i in range(len(iv) - n + 1)]


def score_lines(score) -> dict[str, list[list[int]]]:
    """The pitch lines of the three variants (see module docstring)."""
    part, flat = [], []
    for p in score.parts:
        a = [max(x.midi for x in n.pitches) for n in p.recurse().notes if n.pitches]
        b = [max(x.midi for x in n.pitches) for n in p.flatten().notes if n.pitches]
        if len(a) > 1: part.append(a)
        if len(b) > 1: flat.append(b)
    ev = sorted((float(n.getOffsetInHierarchy(score)) if hasattr(n, "getOffsetInHierarchy") else 0.0, x.midi)
                for n in score.recurse().notes for x in (n.pitches or ()))
    merged = [[m for _, m in ev]] if len(ev) > 1 else []
    return {"part": part, "flat": flat, "merged": merged}


def variant_grams(score) -> dict:
    lines = score_lines(score)
    out = {v: sorted({g for l in ls for g in grams_of(l)}) for v, ls in lines.items()}
    out["seqs"] = [grams_of(l) for l in lines["part"] + lines["merged"]]
    return out


def pages(kinds=KINDS, root: Path = ROOT / "data") -> list[tuple[str, str]]:
    out = []
    for m in sorted(p for k in kinds for p in (root / k).glob("*/manifest.jsonl")):
        for line in m.read_text().splitlines():
            e = json.loads(line)
            out.append((f"{m.parent.name}/{e['page_id']}", e["gt"]))
    return out


def _one(args):
    import music21
    sha, path = args
    return sha, variant_grams(music21.converter.parse(path))


def build(workers=8, cache_path=CACHE):
    cache = json.loads(cache_path.read_text()) if cache_path.exists() else {"files": {}, "pages": {}}
    todo = {}
    for key, path in pages():
        sha = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        cache["pages"][key] = sha
        if sha not in cache["files"]:
            todo[sha] = path
    if todo:
        with Pool(workers) as pool:
            for sha, v in pool.imap_unordered(_one, list(todo.items()), chunksize=8):
                cache["files"][sha] = v
    cache["files"] = {s: v for s, v in cache["files"].items() if s in set(cache["pages"].values())}
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = cache_path.with_name(f".{cache_path.name}.tmp")
    tmp.write_text(json.dumps(cache))
    os.replace(tmp, cache_path)
    return cache


def missing(cache: dict, kinds=KINDS, root: Path = ROOT / "data") -> list[str]:
    """Manifest pages on disk that have no key in the cache (or whose key points at no fingerprint)."""
    return [k for k, _ in pages(kinds, root) if cache["pages"].get(k) not in cache["files"]]


if __name__ == "__main__":
    if sys.argv[1:2] == ["--verify"]:
        c = json.loads(Path(sys.argv[2] if len(sys.argv) > 2 else CACHE).read_text())
        miss = missing(c)
        print(f"{len(pages())} manifest pages on disk, {len(miss)} without a key in the cache", miss[:5])
        sys.exit(1 if miss else 0)
    c = build(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
    print(len(c["pages"]), "pages,", len(c["files"]), "distinct answer files")
