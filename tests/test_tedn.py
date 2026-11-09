"""eval/tedn.py: TEDn as in the olimpic-icdar24 code. Hand-computed values are derived in the comments."""
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.tedn import tedn_line  # noqa: E402
from app.evaluation.TEDn import TEDn  # noqa: E402
from app.linearization.Delinearizer import Delinearizer  # noqa: E402


def note(step, typ="quarter"):
    return f"<note><pitch><step>{step}</step><octave>4</octave></pitch><voice>1</voice><type>{typ}</type></note>"


def part(*notes):
    return ET.fromstring(f"<part id='P1'><measure>{''.join(notes)}</measure></part>")


def test_identical_is_zero():
    r = TEDn(part(note("C"), note("D")), part(note("C"), note("D")))
    assert (r.edit_cost, r.gold_cost) == (0, 11)


def test_one_dropped_note_hand_value():
    # note code = pitch char + voice + type digit + stem ("-" when absent) = 4 chars, e.g. "015-";
    # inserting a note costs 1 + 4 = 5, removing one costs 1.
    # gold tree built from the single root: measure (1) + 2 notes (2 x 5) = 11; pred lacks one note: edit = remove 1.
    r = TEDn(part(note("C")), part(note("C"), note("D")))
    assert (r.edit_cost, r.gold_cost) == (5, 11)  # missing in pred -> INSERT a note into pred: 5, not 1
    r = TEDn(part(note("C"), note("D")), part(note("C")))
    assert (r.edit_cost, r.gold_cost) == (1, 6)  # extra note in pred -> remove: 1; gold = 1 + 5


def test_wrong_pitch_costs_text_distance():
    # "015-" vs "115-": Levenshtein 1 for the pitch character
    r = TEDn(part(note("D")), part(note("C")))
    assert (r.edit_cost, r.gold_cost) == (1, 6)


def test_empty_prediction_is_one():
    gold = open(PROJECT_GT).read()
    e, g = tedn_line("", gold)
    assert e == g and g > 100


LMX_GOLD = ("measure key:fifths:0 time beats:4 beat-type:4 clef:G2 staff:1 clef:F4 staff:2 "
            "C4 quarter staff:1 D4 quarter E4 quarter F4 quarter backup whole C3 whole staff:2")
LMX_DROP = LMX_GOLD.replace("D4 quarter ", "")
LMX_OTHER = ("measure key:fifths:3 time beats:3 beat-type:4 clef:G2 staff:1 clef:F4 staff:2 "
             "A5 eighth staff:1 B5 eighth backup quarter rest quarter staff:2")


def to_xml(lmx):
    d = Delinearizer(keep_fractional_durations=False)
    d.process_text(lmx)
    return ET.tostring(ET.fromstring(f"<score-partwise><part-list/>{ET.tostring(d.part_element, encoding='unicode')}</score-partwise>"),
                       encoding="unicode")


def test_lmx_interface():
    gold = to_xml(LMX_GOLD)
    assert tedn_line(LMX_GOLD, gold)[0] == 0
    e, g = tedn_line(LMX_DROP, gold)
    assert 0 < e / g < 0.5
    e2, g2 = tedn_line(LMX_OTHER, gold)
    assert e2 / g2 > 0.3 and e2 / g2 > e / g
    e3, g3 = tedn_line("", gold)
    assert e3 == g3


PROJECT_GT = str(Path(__file__).resolve().parent.parent / "data/calibration/olimpic-scanned-calib/gt/o0000.musicxml")
