"""G6 leak rule v2 (2026-11-03): score or line vs EVERY eval/calibration answer in data/firewall/eval_grams_v2.json.
Used by ops/leak_check_sources.py and ops/leak_check_lines_v2.py only (train/select.py and firewall/eval_grams.py are untouched).
Metrics per (file, eval page): over the three n-gram variants of the answer (part / flat / merged), the share of the EVAL PAGE
n-grams found among the file n-grams (union of the file's three variants), and the absolute number shared; for short pages the longest
run of consecutive eval n-grams all present in the file. Thresholds: RULESETS below.

Two rule versions, chosen by the environment variable LEAK_RULES (default v2b) or leak_v2.use(name):
  v2a  first version (11-03 morning). An n-gram is "informative" (more than 2 distinct interval values) only inside the run rules;
       containment and file_in_page count every n-gram.
  v2b  second audit (11-03 afternoon). Containment and file_in_page count only informative n-grams (not the repeated-note, scale and
       trill figures that the run rules already ignored), and the run rules also ignore n-grams with fewer than min_pc=3 distinct pitch
       classes among their 7 notes, and, on the merged line only, n-grams whose intervals repeat with a period <= 3 (a chord voicing
       stacked up the keyboard, (3,5,4,3,5,4)). R_rev 16 -> 17. Measured before/after on planted copies, the audit hit sample and
       three null sets: ops/leak_rule_eval.py, docs/LEAK_RULES_V2B.md. max_period (period filter on every line) is kept as an option, off:
       it cost 4 same-music hits to remove 1 false one.
"""
import json
import os
import sys
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.eval_grams_v2 import CACHE, grams_of, score_lines  # noqa: E402

VARIANTS = ("part", "flat", "merged")
SHORT = 40            # eval pages with fewer part n-grams than this use the run rule, not the containment rule
RULESETS = {          # measured: ops/leak_check_sources.py docstring (v2a), docs/LEAK_RULES_V2B.md (v2b)
    "v2a": {"K": 20, "T": 0.4, "R": 12, "R_rev": 16, "trivial_max_distinct": 2, "min_pc": 0, "max_period": 0, "filter_counts": False, "filter_runs": False, "merged_period": 0},
    "v2b": {"K": 20, "T": 0.4, "R": 12, "R_rev": 17, "trivial_max_distinct": 2, "min_pc": 3, "max_period": 0, "filter_counts": True, "filter_runs": True, "merged_period": 3},
}
RULES = {}            # the active rule set (a dict that is changed in place, so `leak_v2.RULES` stays valid for importers)
VERSION = ""
EVAL = {}             # fid -> {"keys": [page keys], "sets": {variant: set}, "seqs": [...], "short": bool, "m": {variant: informative count}}
INDEX = defaultdict(list)   # gram -> [fid * 3 + variant index]


def use(name: str, **override):
    """Select a rule set (and optionally override single numbers, for the parameter search in ops/leak_rule_eval.py)."""
    global VERSION
    RULES.clear(); RULES.update(RULESETS[name]); RULES.update(override)
    VERSION = name
    trivial.cache_clear(); stack_like.cache_clear(); periodic.cache_clear()
    for e in EVAL.values():
        e["m"] = {n: sum(informative(g, True) for g in e["sets"][n]) if RULES["filter_counts"] else len(e["sets"][n]) for n in VARIANTS}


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
    use(os.environ.get("LEAK_RULES", "v2b"))
    return len(EVAL)


def file_grams(score) -> set:
    """Union of the three variants of the file: what an eval page is searched in."""
    return {g for ls in score_lines(score).values() for l in ls for g in grams_of(l)}


@lru_cache(maxsize=None)
def trivial(g) -> bool:
    """A repeated-note figure, trill or scale has <= trivial_max_distinct distinct intervals."""
    return len(set(g)) <= RULES["trivial_max_distinct"]


@lru_cache(maxsize=None)
def stack_like(g) -> bool:
    """v2b: fewer than min_pc distinct pitch classes among the 7 notes (a block chord repeated up the keyboard has 3-4), or intervals
    that repeat with a period <= max_period (a triad or seventh-chord stack, (4,3,5,4,3,5))."""
    if RULES["min_pc"]:
        pitch = [0]
        for i in g:
            pitch.append(pitch[-1] + i)
        if len({x % 12 for x in pitch}) < RULES["min_pc"]:
            return True
    return any(all(g[i] == g[i + q] for i in range(len(g) - q)) for q in range(1, RULES["max_period"] + 1))


def informative(g, counting=False) -> bool:
    """Used by the run rules (counting=False) and by the containment counts (counting=True); each applies the stack filter only when
    filter_runs / filter_counts say so."""
    if trivial(g):
        return False
    return not (RULES["filter_counts"] if counting else RULES["filter_runs"]) or not stack_like(g)


@lru_cache(maxsize=None)
def periodic(g) -> bool:
    """Intervals repeat with a period <= merged_period: a chord stack played up the keyboard."""
    return any(all(g[i] == g[i + q] for i in range(len(g) - q)) for q in range(1, RULES["merged_period"] + 1))


def longest_run(seq, fileset, merged=False) -> int:
    """Distinct informative n-grams in the longest stretch of consecutive eval n-grams that are all in the file
    (a repeated bar counts once, so a loop of one figure cannot make a long run)."""
    best, cur = 0, set()
    for g in seq:
        if g in fileset and informative(g) and not (merged and RULES["merged_period"] and periodic(g)):
            cur.add(g)
            best = max(best, len(cur))
        else:
            cur = set()
    return best


def counted(fileset: set) -> set:
    """The n-grams the containment counts see: all of them in v2a, the informative ones in v2b."""
    return {g for g in fileset if informative(g, True)} if RULES["filter_counts"] else fileset


def metrics(fileset: set) -> list[dict]:
    """One row per eval answer file with any shared n-gram: containment (long pages), run (short pages)."""
    hits = defaultdict(int)
    for g in counted(fileset):
        for code in INDEX.get(g, ()):
            hits[code] += 1
    rows = {}
    for code, k in hits.items():
        fid, vi = divmod(code, 3)
        e = EVAL[fid]
        m = e["m"][VARIANTS[vi]]
        r = rows.setdefault(fid, {"fid": fid, "keys": e["keys"], "short": e["short"], "c": 0.0, "k": 0, "m": 0, "run": 0, "var": ""})
        if not e["short"] and m >= SHORT and k / m > r["c"]:
            r.update(c=k / m, k=k, m=m, var=VARIANTS[vi])
    for r in rows.values():
        if r["short"]:
            sq = EVAL[r["fid"]]["seqs"]
            r["run"] = max((longest_run(s, fileset, i == len(sq) - 1) for i, s in enumerate(sq)), default=0)   # the last line is the merged one
            r["m"] = len(EVAL[r["fid"]]["sets"]["part"])
    return list(rows.values())


def fired(fs: set, seqs: list) -> dict:
    """Every rule that fires, per eval answer file: {fid: {rule: strength}}. fs = union of the file's n-grams, seqs = its ordered n-gram
    lists (part lines and merged line)."""
    R = RULES
    out = defaultdict(dict)
    for r in metrics(fs):
        if not r["short"] and r["c"] >= R["T"] and r["k"] >= R["K"]:
            out[r["fid"]]["containment"] = r["c"]
        elif r["short"] and r["run"] >= R["R"]:
            out[r["fid"]]["run"] = float(r["run"])
    fc = counted(fs)
    hits = defaultdict(int)
    for g in fc:
        for fid in {c // 3 for c in INDEX.get(g, ())}:
            hits[fid] += 1
    for fid, k in hits.items():
        if k >= R["K"] and k / len(fc) >= R["T"]:
            out[fid]["file_in_page"] = k / len(fc)
        elif k >= R["R_rev"]:   # a run of R_rev distinct grams needs at least that many shared
            union = set().union(*EVAL[fid]["sets"].values())
            run = max((longest_run(sq, union, i == len(seqs) - 1) for i, sq in enumerate(seqs)), default=0)
            if run >= R["R_rev"]:
                out[fid]["file_run"] = float(run)
    return out


def file_sets(score):
    lines = score_lines(score)
    fs = {g for ls in lines.values() for l in ls for g in grams_of(l)}
    return fs, [grams_of(l) for l in lines["part"] + lines["merged"]]


def verdict_all(score):
    """The full rule for one score or line: the eval-page rules (containment for long pages, run for short pages) plus the reverse
    direction, which catches a short file or a single system that is a piece of a longer eval page (the eval page then holds far more
    n-grams than the file shares):
      file_in_page: >= T of the FILE n-grams are in one eval page (union of its variants) and >= K are shared;
      file_run:     the longest stretch of consecutive file n-grams all in one eval page has >= R_rev distinct informative n-grams
                    (R_rev = 16: with 12, 6 of 211 Ottoman null files were flagged; with 16, 0).
    -> (rule, score, eval page key) of the strongest hit, or None."""
    return verdict_of(*file_sets(score))


def verdict_of(fs: set, seqs: list):
    cands = [(rule, s, EVAL[fid]["keys"][0]) for fid, d in fired(fs, seqs).items() for rule, s in d.items()]
    return max(cands, key=lambda c: c[1]) if cands else None
