"""G8 proofs: unconstrained top-agreement selection collapses archive diversity and the worst archive, and
the stop rule fires; stratified selection keeps every archive, caps works, and ignores correlated teachers."""
import random

import pytest
from collections import Counter

from train import select as sel

TEACHERS = ["legato", "rokot", "transcoda", "smtpp"]
# legato and rokot make the same mistakes (correlated), the others are independent
CORR = {p: 0.1 for p in sel.teacher_pairs(TEACHERS)}
CORR[("legato", "rokot")] = 0.9


def cleared(pool):
    """Pages through the G6 symbolic check with an empty transcription, so nothing is a leak."""
    return sel.symbolic_clear([dict(p, grams={"t": set()}) for p in pool], {"e": set()})[0]


def make_pool(seed=0):
    rnd = random.Random(seed)
    archives = {"clean_print": 0.9, "bsb_1800s": 0.6, "polona_ms": 0.35, "chant": 0.3}  # typical agreement
    pool = []
    for a, base in archives.items():
        for i in range(500):
            agree = {p: min(1, max(0, base + rnd.gauss(0, 0.1))) for p in sel.teacher_pairs(TEACHERS)}
            agree[("legato", "rokot")] = 0.99  # correlated pair always "agrees"
            pool.append({"id": f"{a}{i}", "archive": a, "era": "x", "notation": "cwmn",
                         "difficulty": "hard" if base < 0.5 else "easy", "work": f"{a}-w{i % 50}", "agree": agree})
    return cleared(pool)


def test_top_agreement_collapses_and_stop_rule_fires():
    pool = make_pool()
    naive = sel.top_agreement(pool, 400)
    strat = sel.select(pool, 400, CORR)
    assert sel.entropy(naive) < 0.5 < 1.9 < sel.entropy(strat)  # 4 archives -> max entropy 2 bits
    assert {p["archive"] for p in strat} == {"clean_print", "bsb_1800s", "polona_ms", "chant"}
    # the round trained on the collapsed pool gets worse on its worst archive -> stop
    rounds = [(0.42, [0.40, 0.44]), (0.47, [0.45, 0.49])]
    assert sel.stop_rule(rounds)
    assert not sel.stop_rule([(0.42, [0.40, 0.44]), (0.41, [0.39, 0.43])])


def test_correlated_teachers_do_not_count():
    p = make_pool()[1500]  # a polona page: real agreement ~0.35, correlated pair says 0.99
    assert abs(sel.independent_agreement(p, CORR, 0.5) - 0.35) < 0.07  # all-pairs mean would be ~0.46


def test_work_cap_and_hard_pages_kept_at_lower_weight():
    strat = sel.select(make_pool(), 400, CORR, work_cap=2)
    per_work = {}
    for p in strat:
        per_work[p["work"]] = per_work.get(p["work"], 0) + 1
    assert max(per_work.values()) <= 2
    hard = [p for p in strat if p["archive"] in ("polona_ms", "chant")]
    assert hard and all(p["weight"] == 0.3 for p in hard)


def test_selection_ranks_by_independent_agreement():
    def page(pid, indep, corr):
        agree = {p: indep for p in sel.teacher_pairs(TEACHERS)}
        agree[("legato", "rokot")] = corr
        return {"id": pid, "archive": "a", "era": "x", "notation": "cwmn", "difficulty": "easy",
                "work": pid, "agree": agree}
    # A: independent teachers agree 0.80. B: only the correlated pair is sure (0.99), the rest 0.72.
    # Mean over all pairs would prefer B (0.765 vs 0.717).
    chosen = sel.select(cleared([page("B", 0.72, 0.99), page("A", 0.80, 0.30)]), 1, CORR)
    assert [p["id"] for p in chosen] == ["A"]


def reference_select(pool, n, teacher_corr, max_corr=0.5, work_cap=20, high_bar=0.8):
    """The original implementation (list.pop(0)), kept to prove the index-pointer version returns the same pages."""
    from collections import Counter, defaultdict
    strata = defaultdict(list)
    for p in pool:
        p = dict(p, score=sel.independent_agreement(p, teacher_corr, max_corr))
        strata[tuple(p[k] for k in sel.STRATUM)].append(p)
    for s in strata.values():
        s.sort(key=lambda p: -p["score"])
    quota = max(1, n // len(strata))
    chosen, per_work = [], Counter()
    for _ in range(2):
        for key, s in strata.items():
            taken = sum(1 for c in chosen if tuple(c[k] for k in sel.STRATUM) == key)
            while s and taken < quota and len(chosen) < n:
                p = s.pop(0)
                if per_work[p["work"]] >= work_cap:
                    continue
                per_work[p["work"]] += 1
                chosen.append(dict(p, weight=1.0 if p["score"] >= high_bar else 0.3))
                taken += 1
        quota *= 2
    return chosen


def test_index_pointer_gives_identical_results_to_pop_zero():
    pool = make_pool()
    for n, cap in [(400, 20), (400, 2), (900, 3), (1999, 20), (50, 1)]:
        assert sel.select(pool, n, CORR, work_cap=cap) == reference_select(pool, n, CORR, work_cap=cap), (n, cap)


def test_select_never_pops_from_the_front_of_a_list(monkeypatch):
    import collections

    class NoPop0(list):
        def pop(self, *a):
            raise AssertionError("list.pop used: quadratic")
    monkeypatch.setattr(sel, "defaultdict", lambda factory: collections.defaultdict(NoPop0))
    assert len(sel.select(make_pool(), 400, CORR)) == 400


def test_strata_inside_one_archive_by_era_notation_difficulty_all_get_their_quota():
    rnd = random.Random(1)
    # ONE archive; strata differ only in era / notation / difficulty, with very different agreement
    kinds = [("1500s", "mensural", "hard", 0.35), ("1700s", "cwmn", "easy", 0.9), ("1900s", "cwmn", "hard", 0.5),
             ("1700s", "tab", "easy", 0.7)]
    pool = []
    for era, notation, diff, base in kinds:
        for i in range(100):
            agree = {p: min(1, max(0, base + rnd.gauss(0, 0.05))) for p in sel.teacher_pairs(TEACHERS)}
            pool.append({"id": f"{era}{notation}{i}", "archive": "only_archive", "era": era, "notation": notation,
                         "difficulty": diff, "work": f"{era}{notation}-w{i}", "agree": agree})
    chosen = sel.select(cleared(pool), 80, {p: 0.1 for p in sel.teacher_pairs(TEACHERS)})
    counts = Counter((p["era"], p["notation"], p["difficulty"]) for p in chosen)
    assert len(chosen) == 80 and set(counts.values()) == {20} and len(counts) == 4, counts


def test_stop_rule_compares_the_last_two_rounds_only():
    ci = lambda v: [v - .01, v + .01]
    # round 1 was best, but the last step (0.30 -> 0.31) is inside the interval: no stop
    assert not sel.stop_rule([(0.10, ci(0.10)), (0.30, ci(0.30)), (0.31, ci(0.31))])
    # round 0 was worst, but the last step (0.20 -> 0.30) is clearly worse: stop
    assert sel.stop_rule([(0.50, ci(0.50)), (0.20, ci(0.20)), (0.30, ci(0.30))])


def test_unmeasured_teacher_pair_is_not_independent():
    # R34: a pair with no measured error correlation must not count as independent evidence
    page = {"agree": {("legato", "rokot"): 0.99, ("rokot", "transcoda"): 0.4}}
    measured_only = {("rokot", "transcoda"): 0.1}
    assert sel.independent_agreement(page, measured_only, 0.5) == 0.4
    assert sel.independent_agreement(page, {}, 0.5) == 0.0  # nothing measured -> no agreement credit at all


def test_pair_exactly_at_the_correlation_bound_does_not_count():
    page = {"agree": {("a", "b"): 0.9, ("a", "c"): 0.3}}
    assert sel.independent_agreement(page, {("a", "b"): 0.5, ("a", "c"): 0.1}, 0.5) == 0.3


def test_symbolic_clear_drops_a_page_whose_transcription_is_a_transposed_eval_answer_and_select_refuses_unchecked():
    import music21 as m21
    from firewall import keys as fw
    test_score = m21.converter.parse(m21.corpus.getWork("bach/bwv66.6"))
    other = m21.converter.parse(m21.corpus.getWork("bach/bwv7.7"))
    eval_grams = {"set/p000": fw.interval_ngrams(test_score)}
    base = {"archive": "a", "era": "x", "notation": "cwmn", "difficulty": "easy", "agree": {("a", "b"): 0.9}}
    pool = [dict(base, id="leak", work="w1", grams={"t1": fw.interval_ngrams(other),
                                                    "t2": fw.interval_ngrams(test_score.transpose("M3"))}),
            dict(base, id="clean", work="w2", grams={"t1": fw.interval_ngrams(other)})]
    kept, leaks = sel.symbolic_clear(pool, eval_grams)
    assert [p["id"] for p in kept] == ["clean"]
    assert [(l[0], l[2], l[3]) for l in leaks] == [("leak", "t2", "set/p000")]
    with pytest.raises(ValueError, match="not cleared"):
        sel.select(pool, 1, {})
    with pytest.raises(ValueError, match="no teacher transcription"):
        sel.symbolic_clear([dict(base, id="x", work="w", grams={})], eval_grams)
    with pytest.raises(ValueError, match="no eval fingerprints"):
        sel.symbolic_clear(pool, {})
