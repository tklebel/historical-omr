"""train/barsum.py: the one bar-sum rule of the beam re-rank and the RL reward. CPU only."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train")]
import barsum  # noqa: E402
import lmx_rewards as L  # noqa: E402

HEAD = "measure key:fifths:0 {time}clef:G2 staff:1 clef:F4 staff:2 "
T44 = "time beats:4 beat-type:4 "
FULL = "C4 voice:1 quarter staff:1 D4 quarter E4 quarter F4 quarter"
LEFT = "backup whole C3 voice:5 whole staff:2"


def line(bars, time=T44):
    return HEAD.format(time=time) + " measure ".join(bars)


def status(text):
    return barsum.bar_status(L.parse(text.split()))


def test_full_bars_are_ok():
    assert status(line([f"{FULL} {LEFT}"] * 4)) == ["ok"] * 4


def test_missing_beat_and_overflow_are_named():
    short = "C4 voice:1 quarter staff:1 D4 quarter rest eighth rest eighth"
    over = FULL + " G4 quarter"
    st = status(line([f"{FULL} {LEFT}", f"{short} {LEFT}", f"{over} {LEFT}", f"{FULL} {LEFT}"]))
    assert st == ["ok", "underfull", "overfull", "ok"]
    assert barsum.bar_sum(L.parse(line([f"{FULL} {LEFT}", f"{short} {LEFT}", f"{FULL} {LEFT}"]).split())) == [("underfull", 1)]


def test_a_short_right_hand_is_not_hidden_by_a_full_left_hand():
    short = "C4 voice:1 quarter staff:1 D4 quarter E4 quarter"
    assert status(line([f"{FULL} {LEFT}", f"{short} {LEFT}", f"{FULL} {LEFT}"]))[1] == "underfull"


def test_whole_bar_rest_fills_the_bar_and_a_partial_second_voice_is_legal():
    mrest = "rest:measure voice:1 staff:1 rest whole"
    two = FULL + " backup whole E3 voice:2 half staff:1"
    assert status(line([f"{FULL} {LEFT}", f"{two} {LEFT}", f"{FULL} {LEFT}"])) == ["ok"] * 3
    assert "overfull" not in status(line([f"{FULL} {LEFT}", f"rest:measure {LEFT}", f"{FULL} {LEFT}"]))


def test_first_and_last_bar_may_be_cut_when_the_staves_agree():
    half_r = "C4 voice:1 quarter staff:1 D4 quarter"
    half_l = "backup half C3 voice:5 half staff:2"
    cut = f"{half_r} {half_l}"
    assert status(line([cut, f"{FULL} {LEFT}", f"{FULL} {LEFT}", cut])) == ["ok"] * 4
    # cut at the line edge but the staves disagree, or the bar is too long: broken as anywhere else
    disagree = f"{half_r} backup half C3 voice:5 quarter staff:2"
    assert status(line([disagree, f"{FULL} {LEFT}", f"{FULL} {LEFT}"]))[0] == "underfull"
    assert status(line([f"{FULL} G4 quarter {LEFT}", f"{FULL} {LEFT}", f"{FULL} {LEFT}"]))[0] == "overfull"


def test_inner_short_bar_with_equal_staves_is_still_broken():
    cut = "C4 voice:1 quarter staff:1 D4 quarter backup half C3 voice:5 half staff:2"
    assert status(line([f"{FULL} {LEFT}", cut, f"{FULL} {LEFT}"]))[1] == "underfull"


def test_a_staff_with_no_voice_in_the_bar_is_not_judged_but_an_empty_bar_is():
    right_only = FULL
    assert status(line([f"{FULL} {LEFT}", right_only, f"{FULL} {LEFT}"])) == ["ok"] * 3
    assert status(line([f"{FULL} {LEFT}", "", f"{FULL} {LEFT}"]))[1] == "underfull"


def test_without_a_time_signature_the_line_decides_and_the_hypotheses_pool():
    bars = [f"{FULL} {LEFT}"] * 4
    st = status(line(bars, time=""))
    assert st == ["ok"] * 4
    short = "C4 voice:1 quarter staff:1 D4 quarter rest eighth rest eighth"
    broken = L.parse(line([bars[0], f"{short} {LEFT}", bars[2], bars[3]], time="").split())
    good = L.parse(line(bars, time="").split())
    sh = barsum.share_ok([broken, good])
    assert sh == [0.75, 1.0]


def test_check_uses_the_shared_rule_and_bar_frac_is_a_share_of_checked_bars():
    short = "C4 voice:1 quarter staff:1 D4 quarter rest eighth rest eighth"
    c = L.check(line([f"{FULL} {LEFT}", f"{short} {LEFT}", f"{FULL} {LEFT}", f"{FULL} {LEFT}"]))
    assert c["bar_sum"] == [("underfull", 1)] and c["bar_frac"] == 0.25


def test_tuplet_dot_and_chord_durations():
    trip = "C4 voice:1 quarter 3in2 staff:1 D4 quarter 3in2 chord G4 quarter 3in2 E4 quarter 3in2 F4 half"   # 3 triplet quarters = 2 beats, the chord adds 0
    dotted = "C4 voice:1 half dot staff:1 D4 quarter"
    assert status(line([f"{trip} {LEFT}", f"{dotted} {LEFT}", f"{FULL} {LEFT}"])) == ["ok"] * 3
