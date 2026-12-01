"""Issue #138: the LMX rule rewards (train/lmx_rewards.py). CPU only; the false-alarm test reads the shared data and is skipped without it."""
import json
import random
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train")]
from lmx_rewards import PILOT_WEIGHTS, check, levenshtein, ned_tok, reward   # noqa: E402

HEAD = "measure key:fifths:{key} time beats:4 beat-type:4 clef:G2 staff:1 clef:F4 staff:2 "


def bar(right: str, left: str = "C3 voice:5 whole staff:2") -> str:
    """One 4/4 bar: right hand in voice 1, then the left hand after a backup of a whole note."""
    return f"{right} backup whole {left}"


def line(bars: list[str], key: int = 0) -> str:
    return HEAD.format(key=key) + " measure ".join(bars)


FULL = "C4 voice:1 quarter staff:1 D4 quarter E4 quarter F4 quarter"
CLEAN = line([bar(FULL), bar(FULL), bar(FULL), bar(FULL)])


# ---- rules -------------------------------------------------------------------------------------------------------------

def test_clean_line_passes_every_rule():
    c = check(CLEAN)
    assert c["n_measures"] == 4 and c["has_time"] and c["n_notes"] == 4 * 5
    assert not any(c[k] for k in ("bar_sum", "key_natural", "key_redundant", "tie_pitch", "slur_same"))


def test_bar_sum_catches_the_missing_beat_of_the_issue_example():
    """4/4 with two quarters and two eighth rests leaves one beat empty (the example of issue #138)."""
    short = "C4 voice:1 quarter staff:1 D4 quarter rest eighth rest eighth"
    c = check(line([bar(FULL), bar(short), bar(FULL), bar(FULL)]))
    assert c["bar_sum"] == [("underfull", 1)] and c["bar_frac"] == 0.25   # one broken bar of four checked (ends are judged since the shared rule)


def test_bar_sum_overfull_triplets_dots_and_no_time_signature():
    over = FULL + " G4 quarter"
    assert check(line([bar(FULL), bar(over), bar(FULL), bar(FULL)]))["bar_sum"] == [("overfull", 1)]
    trip = "C4 voice:1 eighth 3in2 staff:1 D4 eighth 3in2 E4 eighth 3in2 F4 half dot"   # 1/3 * 3 + 3 = 4 quarters
    assert not check(line([bar(FULL), bar(trip), bar(FULL), bar(FULL)]))["bar_sum"]
    no_ts = CLEAN.replace("time beats:4 beat-type:4 ", "")   # bar length from the line itself
    assert not check(no_ts)["bar_sum"]
    short = "C4 voice:1 half staff:1"
    assert check(no_ts.replace(FULL, short, 2).replace(short, FULL, 1))["bar_sum"]   # inner bar 1 shorter than the others


def test_first_and_last_bar_and_partial_second_voice_are_allowed():
    pickup = "C4 voice:1 quarter staff:1"
    assert not check(line([bar(pickup, "C3 voice:5 quarter staff:2"), bar(FULL), bar(FULL), bar(pickup, "C3 voice:5 quarter staff:2")]))["bar_sum"]
    two_voices = FULL + " backup whole E5 voice:2 half staff:1"   # voice 2 covers half the bar only
    assert not check(line([bar(FULL), bar(two_voices), bar(FULL), bar(FULL)]))["bar_sum"]


def test_key_natural_fires_without_a_key_but_not_for_courtesy_naturals():
    nat = "F4 voice:1 quarter natural staff:1 D4 quarter E4 quarter F4 quarter"
    assert check(line([bar(FULL), bar(nat), bar(FULL), bar(FULL)], key=0))["key_natural"] == [(1, "F4")]
    assert not check(line([bar(FULL), bar(nat), bar(FULL), bar(FULL)], key=1))["key_natural"]   # G major: F is sharp, the natural is meaningful
    sharp = "F4 voice:1 quarter sharp staff:1 D4 quarter E4 quarter F4 quarter"
    assert not check(line([bar(FULL), bar(sharp), bar(nat), bar(FULL)], key=0))["key_natural"]   # cancels the sharp of the bar before
    assert not check(line([bar(nat), bar(FULL), bar(FULL), bar(FULL)], key=0))["key_natural"]   # bar 0 is skipped
    assert check(line([bar(FULL), bar(sharp), bar(FULL), bar(FULL)], key=1))["key_redundant"] == [(1, "F4", "sharp")]


def test_tie_between_different_pitches_fires_and_ties_across_line_edges_do_not():
    tied = "C4 voice:1 half staff:1 tied:start C4 half tied:stop"
    assert not check(line([bar(FULL), bar(tied), bar(FULL), bar(FULL)]))["tie_pitch"]
    wrong = "C4 voice:1 half staff:1 tied:start D4 half tied:stop"
    assert check(line([bar(FULL), bar(wrong), bar(FULL), bar(FULL)]))["tie_pitch"]
    into_next = "C4 voice:1 quarter staff:1 D4 quarter E4 quarter F4 quarter tied:start"
    from_prev = "C4 voice:1 quarter staff:1 tied:stop D4 quarter E4 quarter F4 quarter"
    assert not check(line([bar(from_prev), bar(FULL), bar(FULL), bar(into_next)]))["tie_pitch"]


def test_slur_over_two_equal_notes_is_flagged():
    s = "C4 voice:1 half staff:1 slur:start C4 half slur:stop"
    assert check(line([bar(FULL), bar(s), bar(FULL), bar(FULL)]))["slur_same"] == ["C4"]


# ---- edit distance and reward ------------------------------------------------------------------------------------------

def _slow_lev(a, b):
    d = list(range(len(b) + 1))
    for i, x in enumerate(a, 1):
        p, d[0] = d[0], i
        for j, y in enumerate(b, 1):
            p, d[j] = d[j], min(d[j] + 1, d[j - 1] + 1, p + (x != y))
    return d[-1]


def test_levenshtein_matches_the_textbook_loop():
    r = random.Random(0)
    for _ in range(300):
        a = [r.choice("abcd") for _ in range(r.randint(0, 15))]
        b = [r.choice("abcd") for _ in range(r.randint(0, 15))]
        assert levenshtein(a, b) == _slow_lev(a, b)
    assert ned_tok(CLEAN, CLEAN) == 0.0


def test_reward_orders_truth_above_errors_and_unfinished_last():
    wrong_tie = line([bar(FULL), bar("C4 voice:1 half staff:1 tied:start D4 half tied:stop"), bar(FULL), bar(FULL)])
    r_truth, _ = reward(CLEAN, CLEAN)
    r_wrong, info = reward(wrong_tie, CLEAN)
    r_truth_only, _ = reward(wrong_tie, CLEAN, weights={})
    assert r_truth == 0.0 and r_wrong < r_truth_only < r_truth   # the rule penalty adds to the edit distance
    assert r_truth_only - r_wrong == pytest.approx(PILOT_WEIGHTS["tie_pitch"] + PILOT_WEIGHTS["bar_sum"] * info["bar_frac"])
    assert reward(CLEAN, CLEAN, finished=False)[0] == -1.0
    assert reward(CLEAN, None)[0] == 0.0   # no truth (unlabelled scan): rules only



def test_unknown_tokens_are_ignored():
    """The rules read the token string only, so new words (LMX-plus dynamics, #131) or <unk> change nothing."""
    noisy = CLEAN.replace("D4 quarter", "dynamics:p D4 quarter wedge:crescendo").replace("E4 quarter", "E4 quarter fingering:3 <unk>")
    a, b = check(CLEAN), check(noisy)
    extra = sum(t in ("fingering:3", "<unk>") for t in noisy.split())   # the LMX-plus marks are removed first, these two kinds stay
    assert b["n_tokens"] == a["n_tokens"] + extra   # the answer's length counts every word (the length guard should see them)
    assert {k: v for k, v in a.items() if k != "n_tokens"} == {k: v for k, v in b.items() if k != "n_tokens"}


def test_counts_for_the_cheating_guard():
    trip = "C4 voice:1 eighth 3in2 staff:1 D4 eighth 3in2 E4 eighth 3in2 rest half dot"
    c = check(line([bar(FULL), bar(trip), bar(FULL), bar(FULL)]))
    assert (c["n_notes"], c["n_rests"], c["n_tuplets"]) == (3 * 5 + 3 + 1, 1, 3)


def test_whole_bar_rest_fills_the_bar():
    mrest = "rest voice:1 rest:measure staff:1"
    assert not check(line([bar(FULL), bar(mrest), bar(FULL), bar(FULL)]))["bar_sum"]


# ---- false alarms on true scores (shared data) -------------------------------------------------------------------------

TRAIN = ROOT / "data" / "datasets" / "olimpic-synthetic-lmx" / "train.jsonl"


@pytest.mark.skipif(not TRAIN.exists(), reason="shared data not linked")
def test_penalised_rules_rarely_fire_on_true_scores():
    """The two rules with a penalty in the pilot reject few correct training scores: bar_sum at most 6% of lines (5.7% with the shared rule of train/barsum.py, which also judges the first and last bar; 1.6% of bars), tie_pitch at most 3%."""
    rows = [json.loads(l)["lmx"] for l in TRAIN.open()]
    for rule, limit in (("bar_sum", 0.06), ("tie_pitch", 0.03)):   # measured 2026-12-01: 5.7% and 1.6%
        rate = sum(bool(check(t)[rule]) for t in rows) / len(rows)
        assert rate <= limit, (rule, rate)


def test_a_line_of_mostly_whole_bar_rests_is_not_judged_by_a_zero_bar():
    """Whole-bar rests must not make the inferred bar length 0 (then every bar with notes would look overfull)."""
    mrest = "rest voice:1 rest:measure staff:1 backup whole rest voice:5 rest:measure staff:2"
    no_ts = line([mrest, mrest, mrest, bar(FULL), mrest, mrest]).replace("time beats:4 beat-type:4 ", "")
    assert not check(no_ts)["bar_sum"]
    only_rests = line([mrest] * 4).replace("time beats:4 beat-type:4 ", "")
    assert not check(only_rests)["bar_sum"]


def test_an_unclosed_tie_is_not_hidden_by_a_closed_one_in_the_last_bar():
    opened = "C4 voice:1 quarter staff:1 tied:start D4 quarter E4 quarter F4 quarter"   # C4 tie never closed inside the line
    closed = "C4 voice:1 half staff:1 tied:start C4 half tied:stop"
    assert check(line([bar(FULL), bar(opened), bar(FULL), bar(closed)]))["tie_pitch"]


def test_malformed_answers_get_minus_one():
    assert check(CLEAN)["well_formed"]
    for bad in ("", "C4 quarter measure", "measure key:fifths:0 clef:G2 staff:1", CLEAN.replace("D4 quarter", "D4", 1)):
        assert not check(bad)["well_formed"], bad
        assert reward(bad, CLEAN)[0] == -1.0


def test_lmx_plus_marks_and_their_staff_tokens_do_not_move_notes():
    """In LMX-plus every dynamics/wedge/pedal mark is followed by its own staff token, which does not change the notes' staff (#131).
    The rules must give the same result as on the plain LMX of the line."""
    from lmx_rewards import parse, strip_directions
    plain = line([bar(FULL), bar("F4 voice:1 quarter natural staff:1 D4 quarter E4 quarter F4 quarter"), bar(FULL), bar(FULL)], key=1)
    plus = plain.replace("D4 quarter", "dynamics:p staff:2 D4 quarter wedge:crescendo staff:2", 1).replace("E4 quarter", "E4 quarter pedal:start staff:2", 1)
    assert strip_directions(plus.split()) == plain.split()
    assert check(plus) == check(plain)
    right = [e for m in parse(strip_directions(plus.split())) for e in m["events"] if e["kind"] == "note" and e["voice"] == 1]
    assert {e["staff"] for e in right} == {1}


PLUS = ROOT / "data" / "datasets" / "olimpic-synthetic-lmxplus" / "train.jsonl"


@pytest.mark.skipif(not PLUS.exists(), reason="shared data not linked")
def test_rules_agree_on_lmx_and_lmx_plus_true_scores():
    rows = [json.loads(l) for l in PLUS.open()]
    assert all(check(r["lmx"]) == check(r["lmxplus"]) for r in rows)


def test_an_answer_that_breaks_the_parser_gets_minus_one_instead_of_an_error(monkeypatch):
    import lmx_rewards

    def boom(_):
        raise ValueError("odd token")
    monkeypatch.setattr(lmx_rewards, "check", boom)
    r, info = lmx_rewards.reward(CLEAN, CLEAN)
    assert r == -1.0 and not info["well_formed"] and info["ned_tok"] == 0.0


def test_dotted_tuplet_notes_are_not_counted_too_long():
    """The true scores write the tuplet word before the dot ("half 2in1 dot"): 1.5 quarters each, not 2 (review of #145)."""
    dotted = "C4 voice:1 half 2in1 staff:1 dot D4 half 2in1 dot E4 quarter"
    assert not check(line([bar(FULL), bar(dotted), bar(FULL), bar(FULL)]))["bar_sum"]



def test_a_chord_inside_a_tuplet_counts_once():
    """Chord notes share the duration of the first note: a triplet of chords fills one quarter, not three."""
    trip = ("C4 voice:1 eighth 3in2 staff:1 chord E4 eighth 3in2 D4 eighth 3in2 chord F4 eighth 3in2 E4 eighth 3in2 chord G4 eighth 3in2 "
            "F4 quarter G4 half")
    assert not check(line([bar(FULL), bar(trip), bar(FULL), bar(FULL)]))["bar_sum"]


def test_a_tie_across_staves_on_the_same_pitch_is_legal():
    """Cross-staff writing: the tie starts on staff 1 and ends on staff 2, same pitch."""
    rh = "C4 voice:1 half staff:1 D4 half tied:start"
    lh = "D4 voice:5 half staff:2 tied:stop C3 half"
    assert not check(line([bar(FULL), bar(rh, lh), bar(FULL), bar(FULL)]))["tie_pitch"]


def test_a_missing_left_hand_passes_the_rules_but_shows_in_staffs():
    """The rules cannot see a staff that is not there (#145 review); check()["staffs"] against the true score's can."""
    no_left = HEAD.format(key=0) + " measure ".join([FULL] * 4)
    c = check(no_left)
    assert not c["bar_sum"] and not c["tie_pitch"] and c["well_formed"]
    assert c["staffs"] == [1] and check(CLEAN)["staffs"] == [1, 2]


def test_counts_for_ties_slurs_accidentals_and_whole_bar_rests():
    b1 = "C4 voice:1 half staff:1 tied:start slur:start C4 half tied:stop sharp"
    mrest = "rest voice:1 rest:measure staff:1"
    c = check(line([bar(FULL), bar(b1), bar(mrest), bar(FULL)]))
    assert (c["n_ties"], c["n_slurs"], c["n_accidentals"], c["n_measure_rests"], c["n_measures"]) == (1, 1, 1, 1, 4)
    assert c["n_tokens"] == len(line([bar(FULL), bar(b1), bar(mrest), bar(FULL)]).split())
