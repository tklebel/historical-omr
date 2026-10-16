"""Interval n-gram fingerprints (firewall.keys.interval_ngrams, n = SYM_N) of every eval answer in
data/eval/*/manifest.jsonl, for train/select.symbolic_clear. Cached in data/firewall/eval_grams.json keyed by
"<set>/<page_id>" (calibration sets in data/calibration/ included) together with the sha256 of each answer file, so an answer that changes is re-parsed.

usage: python firewall/eval_grams.py [workers]
"""
import hashlib
import json
import os
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.keys import SYM_N, interval_ngrams  # noqa: E402
from ingest import store  # noqa: E402

CACHE = store.ROOT / "firewall" / "eval_grams.json"


def file_grams(path) -> set[tuple]:
    """n-grams of one score file (MusicXML or kern); an unparseable file raises, it is never silently empty."""
    import music21
    return interval_ngrams(music21.converter.parse(str(path)), SYM_N)


def _one(args):
    key, path, sha = args
    return key, sha, sorted(file_grams(path))


def answers(kinds: tuple[str, ...] = ("eval", "calibration")) -> list[tuple[str, str]]:
    """Answers of every eval set and every calibration set (data/calibration/*): neither may ever train."""
    out = []
    for m in sorted(p for k in kinds for p in (store.ROOT / k).glob("*/manifest.jsonl")):
        for line in m.read_text().splitlines():
            e = json.loads(line)
            out.append((f"{m.parent.name}/{e['page_id']}", e["gt"]))
    return out


def build(workers: int = 8, kinds: tuple[str, ...] = ("eval", "calibration")) -> dict[str, set]:
    cache = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    todo = []
    for key, path in answers(kinds):
        sha = hashlib.sha256(Path(path).read_bytes()).hexdigest()
        if cache.get(key, {}).get("sha") != sha:
            todo.append((key, path, sha))
    if todo:
        with Pool(workers) as pool:
            for key, sha, grams in pool.imap_unordered(_one, todo):
                cache[key] = {"sha": sha, "grams": grams}
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        tmp = CACHE.with_name(f".{CACHE.name}.tmp")
        tmp.write_text(json.dumps(cache))
        os.replace(tmp, CACHE)
    keys = {k for k, _ in answers(kinds)}
    return {k: {tuple(g) for g in v["grams"]} for k, v in cache.items() if k in keys}


if __name__ == "__main__":
    g = build(int(sys.argv[1]) if len(sys.argv) > 1 else 8)
    print(len(g), "eval answers;", sum(1 for v in g.values() if not v), "with no n-grams")
