"""G8 proofs: unconstrained top-agreement selection collapses archive diversity and the worst archive, and
the stop rule fires; stratified selection keeps every archive, caps works, and ignores correlated teachers."""
import random

from train import select as sel

TEACHERS = ["legato", "rokot", "transcoda", "smtpp"]
# legato and rokot make the same mistakes (correlated), the others are independent
CORR = {p: 0.1 for p in sel.teacher_pairs(TEACHERS)}
CORR[("legato", "rokot")] = 0.9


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
    return pool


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
    chosen = sel.select([page("B", 0.72, 0.99), page("A", 0.80, 0.30)], 1, CORR)
    assert [p["id"] for p in chosen] == ["A"]
