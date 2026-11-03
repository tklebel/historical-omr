import re

import pytest

from train import kern_target as kt

HUM = """**kern\t**kern\t**dynam
*part1\t*part1\t*part1
*staff2\t*staff1\t*
*clefF4\t*clefG2\t*
*k[b-]\t*k[b-]\t*
*M2/4\t*M2/4\t*
=1\t=1\t=1
4AA-\t8.cc#L\t.
.\t16ccJJ\tp
4r\t4ee-X[\t.
==\t==\t==
*-\t*-\t*-
!!!comment
"""
EKERN = """**ekern_1.0\t**ekern_1.0
*clefF4\t*clefG2
*k[b-]\t*k[b-]
*M2/4\t*M2/4
=-\t=-
4·AA·-\t8·.·cc·#·L
.\t16·cc·JJ
4·r\t4·ee·-·X·[
==\t==
*-\t*-
"""
SAMPLE = ("**ekern_1.0\t**ekern_1.0\n*clefF4\t*clefG2\n*k[b-e-]\t*k[b-e-]\n*M2/4\t*M2/4\n=-\t=-\n4·GGG 4·GG\t4·g\n"
          "8·r\t8·r\n24·FF·LL\t24·f·LL\n=\t=\n*-\t*-\n")
ONE_STAFF = ('<score-partwise version="3.1"><part-list><score-part id="P1"><part-name>x</part-name></score-part></part-list>'
             '<part id="P1"><measure number="1"><attributes><divisions>1</divisions></attributes><note><pitch><step>C</step>'
             '<octave>4</octave></pitch><duration>4</duration><type>whole</type></note></measure></part></score-partwise>')


def test_humdrum_to_ekern_bass_left_dynam_dropped():
    assert kt.humdrum_to_ekern(HUM) == EKERN


def test_treble_spine_left_is_refused():
    swapped = HUM.replace("*staff2\t*staff1", "*staff1\t*staff2")
    with pytest.raises(kt.Unconvertible):
        kt.humdrum_to_ekern(swapped)


def test_grandstaff_sample_is_unchanged_by_normaliser():
    assert kt.normalise_ekern(SAMPLE) == SAMPLE


def test_one_staff_musicxml_returns_none(tmp_path):
    f = tmp_path / "one.musicxml"
    f.write_text(ONE_STAFF)
    assert kt.musicxml_to_ekern(f) is None


def test_ekern_to_one_part_two_staves(tmp_path):
    out = tmp_path / "o.musicxml"
    assert kt.ekern_to_musicxml(SAMPLE, out) == "hum2xml"
    xml = out.read_text()
    assert xml.count("<part ") == 1 and "<staves>2</staves>" in xml
    # bass (left spine) is staff 2: the first GGG chord note sits in an F-clef staff
    assert re.search(r'<clef number="2">\s*<sign>F</sign>', xml)


@pytest.mark.parametrize("tok,ekern", [("1%4c", "00·c"), ("1%6cc", "00·.·cc"), ("1%2c", "0·c"), ("1%8c", "000·c"), ("3%2d", "3%2·d"), ("4c", "4·c"), ("16%3c", "8·.·c"), ("8%3c", "4·.·c"), ("64%3c", "32·.·c"), ("56%3c", "56%3·c")])
def test_rational_duration_is_not_cut_to_first_digits(tok, ekern):
    assert kt.note_to_ekern(tok) == ekern


def test_transpose_and_tremolo_are_removed_before_musicxml2hum():
    xml = b'<?xml version="1.0"?><score-partwise><part id="P1"><measure number="1"><attributes><transpose><chromatic>-2</chromatic></transpose></attributes><note><pitch><step>C</step><octave>4</octave></pitch><notations><ornaments><tremolo type="single">3</tremolo></ornaments></notations></note></measure></part></score-partwise>'
    out = kt.strip_transpose_tremolo(xml)
    assert b"transpose" not in out and b"tremolo" not in out and b"<step>C</step>" in out
    plain = b"<score-partwise/>"
    assert kt.strip_transpose_tremolo(plain) is plain
