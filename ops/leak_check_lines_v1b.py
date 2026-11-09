"""Leak check v1b for line-level training sets, for the lines v1 cannot judge (train/leak_check_lines.py compares interval 6-grams and needs
>= 20 distinct grams in the line; 80% of the humdrum-data lines have fewer).

Rule: a line is excluded when a stretch of RUN = 16 consecutive melodic intervals (measured 11-07 on the 5,604 to 3,189 judged humdrum short lines: run 12 flags 39 originals, 31 inverted, 44 reversed = noise; run 16 flags 3, 1, 4; run 20 flags 0, 0, 0) with at least MIN_DISTINCT = 4 distinct values also occurs
(same order) in one eval or calibration answer. A line with no melodic line of RUN+1 notes or more cannot be judged and is dropped, counted as
"unjudgeable". Why not shorter set-containment n-grams: tried first (4-grams, containment >= 0.9); an inverted or reversed line, which cannot be
a copy, was flagged as often as the original (382 and 376 against 377 of 6,009 lines), so the rule was noise on short lines (ops/ note in DECISIONS).
The ordered 12-interval stretch flags no inverted or reversed line (tests/test_leak_v1b.py and the null count in leak_check_v1b.json).

Eval side: the ordered 6-gram sequences in data/firewall/eval_grams_v2.json (part + merged lines of every answer) are turned back into interval
lists (first gram + last element of each next gram); no eval score is re-parsed.
Output: data/datasets/<set>/leak_check_v1b.json {n_lines, n_short, n_judged, n_unjudgeable, n_excluded_by_match, excluded{id:[run, answer]|"unjudgeable"|"unparsable"}};
with --merge the keys are also added to leak_check.json "excluded" (what train_smt.excluded() reads); the file before the first merge is kept once as leak_check.v1_only.json.
The merge adds to the CURRENT leak_check.json (so it keeps what ops/leak_check_lines_v2.py --merge added) and records the run in "versions".
--out NAME writes the merged result to data/datasets/<set>/NAME and leaves leak_check.json alone (a candidate, for a set a queued run reads).
usage: python ops/leak_check_lines_v1b.py <set> [workers] [--merge | --out leak_check.v1b_candidate.json]
"""
import json
import os
import shutil
import sys
from collections import defaultdict
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.keys import MIN_GRAMS, interval_ngrams, melodic_lines  # noqa: E402
from firewall.leak_record import write_json  # noqa: E402

RUN = int(os.environ.get("V1B_RUN", 16))   # consecutive intervals that must match in order
MIN_DISTINCT = 4     # distinct interval values inside the stretch; fewer is a scale, a trill or a repeated note


def stretches(iv):
    return {tuple(iv[i:i + RUN]) for i in range(len(iv) - RUN + 1) if len(set(iv[i:i + RUN])) >= MIN_DISTINCT}


def eval_stretches() -> dict:
    cache = json.loads((ROOT / "data" / "firewall" / "eval_grams_v2.json").read_text())["files"]
    out = {}
    for sha, v in cache.items():
        s = set()
        for seq in v["seqs"]:
            if seq:
                s |= stretches(list(seq[0]) + [g[-1] for g in seq[1:]])
        if s:
            out[sha] = s
    return out


INDEX = defaultdict(set)
for _k, _s in eval_stretches().items():
    for _g in _s:
        INDEX[_g].add(_k)
N_ANSWERS = len({a for s in INDEX.values() for a in s})


def judge(lines: list):
    """lines = interval lists of the melodic lines. ('unjudgeable', None) when none has RUN+1 notes; else (longest matching stretch count, answer): 1.0/answer when a stretch matches, else 0.0."""
    if not any(len(iv) >= RUN for iv in lines):
        return "unjudgeable", None
    for iv in lines:
        for g in stretches(iv):
            if g in INDEX:
                return 1.0, sorted(INDEX[g])[0]
    return 0.0, None


def check(row: dict):
    import music21
    kern = row["ekern"].replace("·", "").replace("**ekern_1.0", "**kern")
    try:
        score = music21.converter.parse(kern, format="humdrum")
        g6 = interval_ngrams(score, 6)
        lines = [[y - x for x, y in zip(l, l[1:])] for l in melodic_lines(score)]
    except Exception as e:  # noqa: BLE001  music21's humdrum parser raises many types; counted, as in v1
        return row["id"], "unparsable", type(e).__name__
    if len(g6) >= MIN_GRAMS:
        return row["id"], "judged_by_v1", None
    return row["id"], *judge(lines)


def main(source: str, workers: int, merge: bool, out_name: str = "", root: Path = ROOT / "data" / "datasets"):
    d = root / source
    rows = [json.loads(l) for l in open(d / "train.jsonl")]
    with Pool(workers) as p:
        res = p.map(check, rows, chunksize=64)
    exc = {}
    for i, a, b in res:
        if a == "unparsable" or a == "unjudgeable":
            exc[i] = a
        elif a != "judged_by_v1" and a >= 1.0:
            exc[i] = [a, b]
    short = [r for r in res if r[1] != "judged_by_v1"]
    out = {"n_lines": len(rows), "n_short": len(short), "n_judged": sum(1 for r in short if isinstance(r[1], float)),
           "n_unjudgeable": sum(1 for v in exc.values() if v == "unjudgeable"), "n_unparsable": sum(1 for v in exc.values() if v == "unparsable"),
           "n_excluded_by_match": sum(1 for v in exc.values() if isinstance(v, list)),
           "run": RUN, "min_distinct": MIN_DISTINCT, "eval_answers": N_ANSWERS, "excluded": exc}
    write_json(d / "leak_check_v1b.json", out)
    if merge or out_name:
        base = json.loads((d / "leak_check.json").read_text())    # the current file: keeps what v2 --merge added
        keep = d / "leak_check.v1_only.json"
        if not out_name and not keep.exists():
            shutil.copy(d / "leak_check.json", keep)
        merged = dict(base)
        merged["excluded"] = {**base["excluded"], **{k: v for k, v in exc.items() if k not in base["excluded"]}}
        merged["n_excluded"] = len(merged["excluded"])
        merged["v1b"] = {k: out[k] for k in out if k != "excluded"}
        merged["versions"] = {**base.get("versions", {}), "v1b": {"run": RUN, "min_distinct": MIN_DISTINCT, "eval_answers": N_ANSWERS,
                              "n_unjudgeable": out["n_unjudgeable"], "n_unparsable": out["n_unparsable"], "n_excluded_by_match": out["n_excluded_by_match"],
                              "n_added": len(merged["excluded"]) - len(base["excluded"])}}
        write_json(d / (out_name or "leak_check.json"), merged)
    print(json.dumps({k: v for k, v in out.items() if k != "excluded"}))


if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]
    out_name = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else ""
    a = [x for x in a if x != out_name]
    main(a[0], int(a[1]) if len(a) > 1 else 16, "--merge" in sys.argv, out_name)
