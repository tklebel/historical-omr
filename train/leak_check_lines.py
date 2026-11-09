"""G6 symbolic leak check for line-level training sets (issue #28): every training line's interval n-grams
(firewall.keys.interval_ngrams, n = SYM_N) against every eval and calibration answer in data/firewall/eval_grams.json.
A line whose containment with any answer is >= train/select.PSEUDO_LABEL_SYM_THRESHOLD is excluded from training.
A line music21 cannot parse is excluded too (counted): it cannot be cleared.

Output: data/datasets/<source>/leak_check.json {"n_lines", "excluded": {id: [containment, eval page] or "unparsable"},
"eval_answers", "threshold"} (atomic). train/train_smt.py refuses a source without it.

usage: python train/leak_check_lines.py <source> [workers]
"""
import json
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.keys import MIN_GRAMS, SYM_N, interval_ngrams  # noqa: E402
from train.select import PSEUDO_LABEL_SYM_THRESHOLD  # noqa: E402
from firewall.leak_record import write_json  # noqa: E402

EVAL = {k: {tuple(g) for g in v["grams"]} if isinstance(v, dict) else {tuple(g) for g in v}
        for k, v in json.loads((ROOT / "data" / "firewall" / "eval_grams.json").read_text()).items()}
INDEX = defaultdict(set)
for k, gs in EVAL.items():
    for g in gs:
        INDEX[g].add(k)


def line_grams(ekern: str) -> set:
    import music21
    kern = ekern.replace("·", "").replace("**ekern_1.0", "**kern")
    return interval_ngrams(music21.converter.parse(kern, format="humdrum"), SYM_N)


def check(row: dict):
    try:
        g = line_grams(row["ekern"])
    except Exception as e:  # noqa: BLE001  music21's humdrum parser raises many types; the line is excluded and counted
        return row["id"], "unparsable", type(e).__name__
    hits = defaultdict(int)
    for x in g:
        for k in INDEX.get(x, ()):
            hits[k] += 1
    best = max(((n / min(len(g), len(EVAL[k])), k) for k, n in hits.items()
                if min(len(g), len(EVAL[k])) >= MIN_GRAMS), default=(0.0, None))
    return row["id"], best, len(g)


def main(source: str, workers: int, root: Path = ROOT / "data" / "datasets"):
    rows = [json.loads(l) for l in open(root / source / "train.jsonl")]
    with Pool(workers) as p:
        res = p.map(check, rows, chunksize=64)
    excluded = {i: "unparsable" if b == "unparsable" else list(b) for i, b, _ in res
                if b == "unparsable" or b[0] >= PSEUDO_LABEL_SYM_THRESHOLD}
    out = {"n_lines": len(rows), "n_excluded": len(excluded), "threshold": PSEUDO_LABEL_SYM_THRESHOLD, "n": SYM_N,
           "eval_answers": len(EVAL), "versions": {"v1": {"eval_answers": len(EVAL), "collabscore_pages": sum(k.startswith("collabscore") for k in EVAL)}},
           "n_unparsable": sum(v == "unparsable" for v in excluded.values()),
           "n_too_short_to_check": sum(1 for _, b, n in res if b != "unparsable" and n < MIN_GRAMS),
           "excluded": excluded}
    path = root / source / "leak_check.json"
    write_json(path, out)   # fresh "versions": v2 (CollabScore) and v1b must run after this, ops/chain_build_lines.sh checks
    print(json.dumps({k: v for k, v in out.items() if k != "excluded"}))
    print("NOTE v1 covers no CollabScore page: run ops/leak_check_lines_v2.py --merge and ops/leak_check_lines_v1b.py --merge next")


if __name__ == "__main__":
    main(sys.argv[1], int(sys.argv[2]) if len(sys.argv) > 2 else 16)
