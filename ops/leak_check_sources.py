"""G6 leak check for a SCORE-level converted source: every data/converted/<id>/xml/*.musicxml|.mxl is compared (interval
n-grams, whole score and each part separately) with every eval and calibration answer in data/firewall/eval_grams.json.
Excluded when containment >= train/select.PSEUDO_LABEL_SYM_THRESHOLD, or when the file cannot be parsed. Work identity
(composer + title of the MusicXML header, firewall.keys.work_keys) is intersected with the eval works and recorded
under "work_key_matches" (recorded, not excluded).

Output: data/converted/<id>/leak_check.json (atomic).
usage: python ops/leak_check_sources.py <source id> [workers]
"""
import json
import os
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.keys import MIN_GRAMS, SYM_N, interval_ngrams, melodic_lines, work_keys  # noqa: E402
from firewall.pool import eval_work_keys  # noqa: E402
from train.select import PSEUDO_LABEL_SYM_THRESHOLD  # noqa: E402

GRAMS_FILE = ROOT / "data" / "firewall" / "eval_grams.json"
CHECK_ENABLED = True  # tests switch it off to show the planted case failing
EVAL, INDEX, EVAL_KEYS = {}, defaultdict(set), set()


def load_eval(grams_file=GRAMS_FILE):
    EVAL.clear(); INDEX.clear()
    for k, v in json.loads(Path(grams_file).read_text()).items():
        EVAL[k] = {tuple(g) for g in (v["grams"] if isinstance(v, dict) else v)}
        for g in EVAL[k]:
            INDEX[g].add(k)
    EVAL_KEYS.clear(); EVAL_KEYS.update(eval_work_keys())


def best_containment(grams: set):
    hits = defaultdict(int)
    for x in grams:
        for k in INDEX.get(x, ()):
            hits[k] += 1
    return max(((n / min(len(grams), len(EVAL[k])), k) for k, n in hits.items()
                if min(len(grams), len(EVAL[k])) >= MIN_GRAMS), default=(0.0, None))


def part_gram_sets(score) -> list[set]:
    sets = [interval_ngrams(score, SYM_N)]
    for line in melodic_lines(score):
        iv = [b - a for a, b in zip(line, line[1:])]
        sets.append({tuple(iv[i:i + SYM_N]) for i in range(len(iv) - SYM_N + 1)})
    return sets


def check(path: str):
    import music21
    try:
        score = music21.converter.parse(path)
        best = max((best_containment(g) for g in part_gram_sets(score)), default=(0.0, None))
        md = score.metadata
        meta = {"composer": (md.composer or "") if md else "", "title": ((md.title or md.movementName or "") if md else "")}
        keys = sorted(work_keys(meta) & EVAL_KEYS) if (meta["composer"] or meta["title"]) else []
    except Exception as e:  # noqa: BLE001  music21 raises many types on bad files; the file is excluded and counted
        return path, "unparsable", [], type(e).__name__
    return path, best, keys, None


def run(source: str, workers: int = 12, root: Path = ROOT / "data" / "converted") -> dict:
    d = root / source
    files = sorted(p for p in (d / "xml").iterdir() if p.suffix in (".musicxml", ".mxl"))
    load_eval()
    with Pool(workers, initializer=load_eval) as pool:
        res = pool.map(check, [str(p) for p in files], chunksize=16)
    excluded, wk = {}, {}
    for path, best, keys, _ in res:
        name = Path(path).name
        if best == "unparsable":
            excluded[name] = "unparsable"
        elif CHECK_ENABLED and best[0] >= PSEUDO_LABEL_SYM_THRESHOLD:
            excluded[name] = [best[0], best[1]]
        if keys:
            wk[name] = keys
    out = {"n_files": len(files), "excluded": excluded, "eval_answers": len(EVAL), "threshold": PSEUDO_LABEL_SYM_THRESHOLD,
           "n": SYM_N, "n_unparsable": sum(v == "unparsable" for v in excluded.values()),
           "n_work_key_matches": len(wk), "work_key_matches": wk}
    tmp = d / ".leak_check.json.tmp"
    tmp.write_text(json.dumps(out, indent=0))
    os.replace(tmp, d / "leak_check.json")
    return out


if __name__ == "__main__":
    o = run(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 12)
    print(f"{sys.argv[1]} n_files={o['n_files']} n_excluded={len(o['excluded'])} n_unparsable={o['n_unparsable']} "
          f"n_work_key_matches={o['n_work_key_matches']}")
