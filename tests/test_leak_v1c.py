"""Leak check v1c (ops/leak_check_lines_v1c.py), fixtures from the unchanged-eval-answer controls (data/datasets/arrangement-leak-probe-controls):
o0226 (a *^ spine split music21 reads as one merged part) and o2411 (a line of 3,3,3,-9 with only 2 distinct intervals) were kept by v1+v2+v1b;
v1c must exclude both. A planted transposed excerpt is excluded. Real training lines of the synthetic OLiMPiC set mostly stay.
BREAK_V1C=1 empties the eval index: every exclusion-by-match case must then fail."""
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
sys.path.insert(0, str(Path(__file__).resolve().parent))
from ops import leak_check_lines_v1b as b1b  # noqa: E402
from ops import leak_check_lines_v1c as v  # noqa: E402
from test_leak_v1b import kern_line, planted_midis  # noqa: E402

D = Path(v.ROOT) / "data" / "datasets"


def control(page):
    for l in open(D / "arrangement-leak-probe-controls" / "train.jsonl"):
        r = json.loads(l)
        if r["id"] == f"planted/ident/{page}":
            return r
    raise AssertionError(page)


def run(row):
    if os.environ.get("BREAK_V1C"):
        v.INDEX.clear()
        v.ANS_HIST[:] = 0
    return v.check(row)


def test_v1b_keeps_both_controls():   # documents the hole
    for p in ("o0226", "o2411"):
        _, a, _ = b1b.check(control(p))
        assert a in ("judged_by_v1", 0.0), (p, a)


@pytest.mark.xfail(strict=True, reason="o0226: the kern line has 31 notes, the answer 39, longest shared run 7, pitch overlap 0.52: no rule found inside the noise budget")
def test_merged_spine_control_excluded():
    _, a, _ = run(control("o0226"))
    assert a == 1.0, a


def test_same_notes_other_order_excluded():   # o0816: 57 notes both, longest shared run 13 < 16; caught by the pitch-histogram rule
    _, a, _ = run(control("o0816"))
    assert a == 1.0, a


@pytest.mark.xfail(strict=True, reason="13 of 2,422 unchanged answers stay after v1c (list in WORKER_STATE_V1C.md)")
def test_control_set_zero_kept():
    d = D / "arrangement-leak-probe-controls-v1c"
    n = sum(1 for _ in open(d / "train.jsonl"))
    assert n - len(json.loads((d / "leak_check.json").read_text())["excluded"]) == 0


def test_two_distinct_intervals_control_unjudgeable():
    _, a, _ = run(control("o2411"))
    assert a == "unjudgeable", a


def test_planted_copy_excluded():
    _, a, _ = run({"id": "x", "ekern": kern_line(planted_midis())})
    assert a == 1.0, a


def test_synthetic_training_lines_mostly_stay():
    rows = [json.loads(l) for i, l in enumerate(open(D / "olimpic-synthetic-lmx" / "train.jsonl")) if i % 70 == 0][:200]
    res = [run(r) for r in rows]
    n_exc = sum(1 for _, a, _ in res if a == "unjudgeable" or a == "unparsable" or a == 1.0)
    print("excluded", n_exc, "of", len(rows))
    assert n_exc / len(rows) < 0.5


# ---- score-level mode: apply_score_level(rows=[(id, score, status)]) -> {id: reason}; status in match | clean | unjudgeable | unparsable ----
def test_score_level_fragment_dropped_with_matched_sibling():
    out = v.apply_score_level([("a", "S", "match"), ("b", "S", "clean"), ("c", "T", "clean")])
    assert set(out) == {"a", "b"} and out["b"] == "score_matched"


def test_score_level_unjudgeable_in_matched_score_dropped():
    out = v.apply_score_level([("a", "S", "match"), ("u", "S", "unjudgeable")])
    assert set(out) == {"a", "u"}


def test_score_level_unjudgeable_in_clean_score_with_judged_lines_kept():
    out = v.apply_score_level([("k", "S", "clean"), ("u", "S", "unjudgeable")])
    assert out == {}


def test_score_level_score_without_judged_lines_dropped_whole():
    out = v.apply_score_level([("u1", "S", "unjudgeable"), ("u2", "S", "unjudgeable"), ("k", "T", "clean")])
    assert set(out) == {"u1", "u2"} and out["u1"] == "score_unjudgeable"


def test_earlier_steps_matches_count_as_matched_in_score_level():   # v1/v2/v1b store a match as a list, a non-match drop as a string
    ex = {"a": [0.4, "p"], "b": "unjudgeable", "c": [1.0, "q", "rule"], "d": "unparsable"}
    assert v.earlier_matched(ex) == {"a", "c"}


# ---- round 3: non-formula trigger ----
def test_formula_constants_named():
    assert v.FIG_MAX_PERIOD == 12 and v.FIG_SHARE == 0.4


def test_arpeggio_run_is_formula_melody_is_not():
    arp = [12, 4, 3, -19] * 5
    mel = [4, -6, 4, -5, 12, -9, -5, 3, 11, -16, 16, -12, 0, 5, -7, 3, 0, 6, -7, 5]
    assert v.is_formula(arp) and not v.is_formula(mel)


def test_nonformula_trigger_keeps_score_whose_only_match_is_formula():
    items = [("a", "S", "match_formula"), ("b", "S", "clean"), ("u", "S", "unjudgeable")]
    assert v.apply_score_level(items) == {}


def test_nonformula_trigger_drops_whole_score_on_a_real_match():
    out = v.apply_score_level([("a", "S", "match"), ("f", "S", "match_formula"), ("b", "S", "clean")])
    assert set(out) == {"a", "f", "b"}


def test_formula_matched_line_alone_in_unjudged_score_not_counted_as_judged_gap():   # a formula match is a judged line
    out = v.apply_score_level([("f", "S", "match_formula"), ("u", "S", "unjudgeable")])
    assert out == {}


def test_hist_threshold_is_a_named_constant():
    assert v.PITCHSET_OVERLAP == float(os.environ.get("V1C_HIST", 0.85))
