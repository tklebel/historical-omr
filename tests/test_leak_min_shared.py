"""symbolic_clear with the minimum-shared-grams rule (amendment to prereg #41, T178): a planted near-copy of an eval answer must
be flagged; a short generic page that reaches containment 0.25 by sharing a few grams must not be (old rule: flagged)."""
from train import select as sel


def grams(lo, hi):
    return {(i, i + 1, i + 2, i + 3, i + 4) for i in range(lo, hi)}   # distinct fake 6-gram stand-ins


BASE = {"archive": "a", "era": "x", "notation": "cwmn", "difficulty": "easy", "agree": {("a", "b"): 0.9}}


def pool(*pages):
    return [dict(BASE, id=i, work=i, grams={"t": g}) for i, g in pages]


EVAL = {"e/short": grams(0, 24), "e/long": grams(1000, 1200)}


def test_planted_near_copy_is_flagged():
    near_copy = grams(1000, 1190) | grams(5000, 5003)      # 190 of 200 grams of the long answer, plus noise
    kept, leaks = sel.symbolic_clear(pool(("copy", near_copy)), EVAL)
    assert kept == [] and [(l[0], l[3]) for l in leaks] == [("copy", "e/long")]


def test_generic_page_with_few_shared_grams_passes_the_new_rule_and_is_flagged_by_the_old_one():
    generic = grams(0, 7) | grams(9000, 9023)               # 7 shared with the 24-gram answer: 7/24 = 0.29 >= 0.25, 7 < 9
    kept, leaks = sel.symbolic_clear(pool(("generic", generic)), EVAL)
    assert [p["id"] for p in kept] == ["generic"] and leaks == []
    kept_old, leaks_old = sel.symbolic_clear(pool(("generic", generic)), EVAL, min_shared=0)
    assert kept_old == [] and leaks_old[0][0] == "generic"


def test_nine_shared_grams_with_containment_over_threshold_is_flagged():
    nine = grams(0, 9) | grams(9000, 9021)
    assert sel.symbolic_clear(pool(("nine", nine)), EVAL)[0] == []
