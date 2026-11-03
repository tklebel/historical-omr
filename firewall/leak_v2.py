"""G6 leak rule v2 (2026-11-03): score or line vs EVERY eval/calibration answer in data/firewall/eval_grams_v2.json.
Used by ops/leak_check_sources.py and ops/leak_check_lines_v2.py only (train/select.py and firewall/eval_grams.py are untouched).
Metrics per (file, eval page): over the three n-gram variants of the answer (part / flat / merged), the share of the EVAL PAGE
n-grams found among the file n-grams (union of the file's three variants), and the absolute number shared; for short pages the longest
run of consecutive eval n-grams all present in the file. Thresholds: see RULES (chosen from data, see ops/leak_check_sources.py docstring).
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.eval_grams_v2 import CACHE, grams_of, score_lines  # noqa: E402

VARIANTS = ("part", "flat", "merged")
SHORT = 40            # eval pages with fewer part n-grams than this use the run rule, not the containment rule
RULES = {"K": 20, "T": 0.4, "R": 12, "R_rev": 16, "trivial_max_distinct": 2}   # measured: ops/leak_check_sources.py docstring
EVAL = {}             # fid -> {"key": [page keys], "sets": {variant: set}, "seqs": [...], "short": bool}
INDEX = defaultdict(list)   # gram -> [fid * 3 + variant index]


def load(cache_path=CACHE):
    EVAL.clear(); INDEX.clear()
    c = json.loads(Path(cache_path).read_text())
    keys = defaultdict(list)
    for k, sha in c["pages"].items():
        keys[sha].append(k)
    for fid, (sha, v) in enumerate(sorted(c["files"].items())):
        sets = {n: {tuple(g) for g in v[n]} for n in VARIANTS}
        EVAL[fid] = {"keys": keys[sha], "sets": sets, "seqs": [[tuple(g) for g in s] for s in v["seqs"]],
                     "short": len(sets["part"]) < SHORT}
        for vi, n in enumerate(VARIANTS):
            for g in sets[n]:
                INDEX[g].append(fid * 3 + vi)
    return len(EVAL)


def file_grams(score) -> set:
    """Union of the three variants of the file: what an eval page is searched in."""
    return {g for ls in score_lines(score).values() for l in ls for g in grams_of(l)}


def informative(g) -> bool:
    return len(set(g)) > RULES["trivial_max_distinct"]


def longest_run(seq, fileset) -> int:
    """Distinct informative n-grams in the longest stretch of consecutive eval n-grams that are all in the file
    (a repeated bar counts once, so a loop of one figure cannot make a long run)."""
    best, cur = 0, set()
    for g in seq:
        if g in fileset and informative(g):
            cur.add(g)
            best = max(best, len(cur))
        else:
            cur = set()
    return best


def metrics(fileset: set) -> list[dict]:
    """One row per eval answer file with any shared n-gram: containment (long pages), run (short pages)."""
    hits = defaultdict(int)
    for g in fileset:
        for code in INDEX.get(g, ()):
            hits[code] += 1
    rows = {}
    for code, k in hits.items():
        fid, vi = divmod(code, 3)
        e = EVAL[fid]
        m = len(e["sets"][VARIANTS[vi]])
        r = rows.setdefault(fid, {"fid": fid, "keys": e["keys"], "short": e["short"], "c": 0.0, "k": 0, "m": 0, "run": 0, "var": ""})
        if not e["short"] and m >= SHORT and k / m > r["c"]:
            r.update(c=k / m, k=k, m=m, var=VARIANTS[vi])
    for r in rows.values():
        if r["short"]:
            r["run"] = max((longest_run(s, fileset) for s in EVAL[r["fid"]]["seqs"]), default=0)
            r["m"] = len(EVAL[r["fid"]]["sets"]["part"])
    return list(rows.values())


def verdict(rows: list[dict]):
    """(rule, score, eval page key) of the strongest hit that excludes, else None."""
    best = None
    for r in rows:
        if not r["short"] and r["c"] >= RULES["T"] and r["k"] >= RULES["K"]:
            cand = ("containment", r["c"], r["keys"][0])
        elif r["short"] and r["run"] >= RULES["R"]:
            cand = ("run", float(r["run"]), r["keys"][0])
        else:
            continue
        if best is None or cand[1] > best[1]:
            best = cand
    return best


def verdict_all(score):
    """The full v2 rule for one score or line: the eval-page rules above plus the reverse direction, which catches a short file or
    a single system that is a piece of a longer eval page (the eval page then holds far more n-grams than the file shares):
      file_in_page: >= T of the FILE n-grams are in one eval page (union of its variants) and >= K are shared;
      file_run:     the longest stretch of consecutive file n-grams all in one eval page has >= R_rev distinct informative n-grams
                    (R_rev = 16: with 12, 6 of 211 Ottoman null files were flagged; with 16, 0).
    -> (rule, score, eval page key) of the strongest hit, or None."""
    lines = score_lines(score)
    fs = {g for ls in lines.values() for l in ls for g in grams_of(l)}
    seqs = [grams_of(l) for l in lines["part"] + lines["merged"]]
    cands = []
    v = verdict(metrics(fs))
    if v:
        cands.append(v)
    hits = defaultdict(int)
    for g in fs:
        for fid in {c // 3 for c in INDEX.get(g, ())}:
            hits[fid] += 1
    for fid, k in hits.items():
        if k >= RULES["K"] and k / len(fs) >= RULES["T"]:
            cands.append(("file_in_page", k / len(fs), EVAL[fid]["keys"][0]))
        elif k >= RULES["R_rev"]:   # a run of R_rev distinct grams needs at least that many shared
            union = set().union(*EVAL[fid]["sets"].values())
            run = max((longest_run(sq, union) for sq in seqs), default=0)
            if run >= RULES["R_rev"]:
                cands.append(("file_run", float(run), EVAL[fid]["keys"][0]))
    return max(cands, key=lambda c: c[1]) if cands else None
