"""T0 join rule (docs/reviews/t0_cut_prereg_1124.md): text of half 2 loses its header after the first 'measure'; a half that hit the length
limit or does not start with 'measure' makes the line a failure (None, nothing repaired)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT)]
from ops.t0_score import join_halves  # noqa: E402

H1 = "measure key:fifths:2 time:3/4 clef:G2 staff:1 clef:F4 staff:2 rest quarter C5 quarter"
H2 = "measure key:fifths:2 time:3/4 clef:G2 staff:1 clef:F4 staff:2 D5 quarter measure E5 half"


def test_header_removed_after_first_measure_only():
    assert join_halves(H1, False, H2, False) == H1 + " " + "measure D5 quarter measure E5 half"


def test_only_leading_header_tokens_dropped():
    assert join_halves("measure A4 quarter", False, "measure clef:G2 staff:1 B4 quarter key:fifths:1", False) == "measure A4 quarter measure B4 quarter key:fifths:1"


def test_half2_without_header():
    assert join_halves("measure A4 quarter", False, "measure B4 quarter", False) == "measure A4 quarter measure B4 quarter"


def test_failure_rules():
    assert join_halves(H1, True, H2, False) is None   # half 1 hit the length limit
    assert join_halves(H1, False, H2, True) is None   # half 2 hit the length limit
    assert join_halves("", False, H2, False) is None
    assert join_halves("key:fifths:2 measure A4 quarter", False, H2, False) is None   # does not start with 'measure'
    assert join_halves(H1, False, "clef:G2 measure A4 quarter", False) is None


def test_half2_that_is_only_a_header():
    assert join_halves("measure A4 quarter", False, "measure key:fifths:1 clef:G2 staff:1", False) == "measure A4 quarter"
