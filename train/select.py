"""G8: diversity- and hardness-aware selection of machine-labelled (pseudo-labelled) pages.

Unconstrained "take the pages the teachers agree on most" collapses onto easy archives and clean prints.
Instead:
- stratified quotas per (archive, era, notation, difficulty) stratum, filled by agreement within a stratum;
- a per-work cap so one popular work cannot dominate;
- agreement counts only between teachers whose measured error correlation (G7) is below a bound;
- pages below the agreement bar are not dropped: they enter a lower-weight tier.
Round over round the worst archive on tuning-dev is the stop signal.

Before any of that, G6: symbolic_clear() drops every page where some teacher's transcription shares a melody with an
eval answer (interval n-gram containment >= PSEUDO_LABEL_SYM_THRESHOLD), and select() refuses any page it has not
cleared. On scans this is the only key that catches a different scan of an eval work (DECISIONS 2026-10-13).
"""
import math
from collections import Counter, defaultdict
from itertools import combinations

from firewall.keys import containment

STRATUM = ("archive", "era", "notation", "difficulty")
CLEARED = "symbolic-clear"
# Measured on real OMR output (ops/calibrate_sym.py -> data/firewall/sym_calibration.json, 2026-10-13): copista-28m,
# copista-2m and Audiveris transcriptions of 681 eval pages vs their own answer and vs every answer of another set.
# At 0.25, a page caught by any tool: quartets 100%, Lieder 97%, Polish 84%, handwritten MusiCorpus 5%; wrongly flagged
# 0.7% of pages. (keys.SYM_THRESHOLD 0.3, measured on clean transpositions, stays for clean symbolic sources.)
# Handwritten leaks are NOT caught this way: they rest on book exclusion, pHash and work identity (DECISIONS 2026-10-13).
PSEUDO_LABEL_SYM_THRESHOLD = 0.25
# Declared 2026-11-24 before any pseudo-label line was seen (amendment to prereg #41; docs/reviews/leak_recalibration_1124.md,
# T178, cold audit 11-24, Manager decision): a page is a leak only when containment >= PSEUDO_LABEL_SYM_THRESHOLD AND at least
# PSEUDO_LABEL_MIN_SHARED interval 6-grams are shared with the eval answer. Short generic answers (median 28 grams) reach
# containment 0.25 with 5-6 shared grams by chance. min10 is the listed alternative; min11 was not chosen. The 20-gram floor
# (firewall.keys.MIN_GRAMS) stays. LIMIT: this catches NEAR-CLEAN COPIES of eval items; it does not show that no eval item leaks
# (planted 5% copies missed 3.4%, deletion-only noise 11.7%, entries with 20-24 grams 8.5%). Selected on the clean OLiMPiC tuning
# lines, which are also the ablation's tuning/test set, so the false-flag numbers are optimistic for that set. The line-set leak
# check train/leak_check_lines.py keeps the plain 0.25 rule on purpose (it protects training sets, it is not the pseudo-label path).
PSEUDO_LABEL_MIN_SHARED = 9


def symbolic_clear(pool: list[dict], eval_grams: dict[str, set], min_shared: int | None = None) -> tuple[list[dict], list[tuple]]:
    """page["grams"]: {teacher: interval n-grams of its transcription}; eval_grams: {eval page id: n-grams of the answer}.
    A page leaks when containment >= PSEUDO_LABEL_SYM_THRESHOLD with an answer it shares at least min_shared n-grams with
    (default PSEUDO_LABEL_MIN_SHARED; min_shared=0 is the old containment-only rule, for the 'strict' comparison).
    Returns (pages marked cleared, leaks as (page id, containment, teacher, eval page id))."""
    ms = PSEUDO_LABEL_MIN_SHARED if min_shared is None else min_shared
    if not eval_grams:
        raise ValueError("no eval fingerprints given: the check would clear every page")
    kept, leaks = [], []
    for p in pool:
        if not p.get("grams"):
            raise ValueError(f"page {p['id']} has no teacher transcription fingerprint; it cannot be cleared")
        c, t, e = max(((containment(g, eg), t, e) for t, g in p["grams"].items() for e, eg in eval_grams.items()
                       if len(g & eg) >= ms), default=(0.0, None, None))
        if c >= PSEUDO_LABEL_SYM_THRESHOLD:
            leaks.append((p["id"], c, t, e))
        else:
            kept.append(dict(p, firewall=CLEARED))
    return kept, leaks


def independent_agreement(page: dict, teacher_corr: dict[tuple, float], max_corr: float) -> float:
    """Mean pairwise agreement over teacher pairs whose error correlation is below max_corr.
    page["agree"]: {(t1, t2): similarity in [0, 1]}."""
    vals = [v for pair, v in page["agree"].items()
            if teacher_corr.get(tuple(sorted(pair)), 1.0) < max_corr]
    return sum(vals) / len(vals) if vals else 0.0


def select(pool: list[dict], n: int, teacher_corr: dict, max_corr: float = 0.5, work_cap: int = 20,
           high_bar: float = 0.8) -> list[dict]:
    """Return n pages with a "weight": 1.0 for high-agreement pages, 0.3 below the bar."""
    unchecked = [p["id"] for p in pool if p.get("firewall") != CLEARED]
    if unchecked:
        raise ValueError(f"{len(unchecked)} pages not cleared by symbolic_clear (G6), e.g. {unchecked[:3]}")
    strata = defaultdict(list)
    for p in pool:
        p = dict(p, score=independent_agreement(p, teacher_corr, max_corr))
        strata[tuple(p[k] for k in STRATUM)].append(p)
    for s in strata.values():
        s.sort(key=lambda p: -p["score"])
    quota = max(1, n // len(strata))
    chosen, per_work = [], Counter()
    next_page = dict.fromkeys(strata, 0)  # index pointer per stratum: no list.pop(0)
    taken = Counter()
    for _ in range(2):  # second pass redistributes quota left unused by small strata
        for key, s in strata.items():
            while next_page[key] < len(s) and taken[key] < quota and len(chosen) < n:
                p = s[next_page[key]]
                next_page[key] += 1
                if per_work[p["work"]] >= work_cap:
                    continue
                per_work[p["work"]] += 1
                chosen.append(dict(p, weight=1.0 if p["score"] >= high_bar else 0.3))
                taken[key] += 1
        quota *= 2
    return chosen


def top_agreement(pool: list[dict], n: int) -> list[dict]:
    """The naive policy G8 replaces (kept for the proof): mean agreement over all pairs, top n."""
    scored = [dict(p, score=sum(p["agree"].values()) / len(p["agree"])) for p in pool]
    return sorted(scored, key=lambda p: -p["score"])[:n]


def entropy(pages: list[dict], key: str = "archive") -> float:
    c = Counter(p[key] for p in pages)
    tot = sum(c.values())
    return -sum(v / tot * math.log2(v / tot) for v in c.values())


def stop_rule(worst_archive_by_round: list[tuple[float, list[float]]]) -> bool:
    """[(worst-archive NED, its 95% CI), ...] per round. Stop when the latest round's worst archive is worse
    than the previous round's beyond the CI (lower NED is better)."""
    if len(worst_archive_by_round) < 2:
        return False
    (prev, _), (_, ci) = worst_archive_by_round[-2], worst_archive_by_round[-1]
    return ci[0] > prev


def teacher_pairs(teachers: list[str]) -> list[tuple]:
    return [tuple(sorted(p)) for p in combinations(teachers, 2)]
