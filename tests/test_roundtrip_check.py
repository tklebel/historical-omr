"""ops/roundtrip_check.py: an identical round trip scores 100%, one changed pitch scores lower, a crashing back-conversion is a failure.
Run with .venv/bin/python -m pytest tests/test_roundtrip_check.py"""
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops"))
import roundtrip_check as rc  # noqa: E402


def piano_xml(path):
    import music21 as m21
    score = m21.stream.Score()
    for clef, pitch in ((m21.clef.TrebleClef(), "C5"), (m21.clef.BassClef(), "C3")):
        p = m21.stream.PartStaff()
        p.insert(0, m21.instrument.Piano())
        p.append(clef)
        for _ in range(4):
            p.append(m21.note.Note(pitch, type="whole"))
        score.insert(0, p)
    score.write("musicxml", fp=str(path))


def job(tmp_path, monkeypatch, back):
    xml, fmt_out = tmp_path / "a.musicxml", tmp_path / "a.ekern"
    piano_xml(xml)
    fmt_out.write_text("x")  # the format file only has to exist: the back-conversion is the stub under test

    def stub(xml_path, out_file, work):
        return back(Path(xml_path), work)
    monkeypatch.setattr(rc, "back_kern", stub)
    return ("kern", str(xml), str(fmt_out))


def test_identical_round_trip_is_100_percent(tmp_path, monkeypatch):
    def same(xml, work):
        shutil.copy(xml, work / "b.musicxml")
        return work / "b.musicxml", xml, None
    r = rc.check_one(job(tmp_path, monkeypatch, same))
    assert r["back_ok"] and r["notes_equal"] and r["measures_equal"] and r["pitches"] > 0 and r["pitches_found"] == r["pitches"]
    assert r["ed"] == 0 and r["numsyms"] > 0


def test_one_changed_pitch_is_below_100_percent(tmp_path, monkeypatch):
    def changed(xml, work):
        text = xml.read_text()
        assert "<step>C</step>" in text
        (work / "b.musicxml").write_text(text.replace("<step>C</step>", "<step>D</step>", 1))
        return work / "b.musicxml", xml, None
    r = rc.check_one(job(tmp_path, monkeypatch, changed))
    assert r["back_ok"] and r["notes_equal"] and r["pitches_found"] == r["pitches"] - 1 and r["ed"] > 0


def test_crashing_back_conversion_is_a_failure(tmp_path, monkeypatch):
    def crash(xml, work):
        raise RuntimeError("boom")
    r = rc.check_one(job(tmp_path, monkeypatch, crash))
    assert r["ok_convert"] and not r["back_ok"] and "crash" in r["reason"] and "notes_equal" not in r
    s = rc.summarise("kern", 1, [r])
    assert s["n_back_ok"] == 0 and s["notes_match_rate"] is None and s["pitch_match_rate"] is None and s["failures"]


def stat(*measures):  # one part: measures = lists of pitch names
    from collections import Counter
    return (sum(len(m) for m in measures), len(measures), [Counter(m) for m in measures])


def test_all_parts_are_compared_part_by_part():
    two = [stat(["C5", "D5"]), stat(["C3"], ["E3"])]
    assert rc.compare_groups(two, two) == {"notes_equal": True, "rests_equal": True, "measures_equal": True, "pitches": 4, "pitches_found": 4}
    wrong_second = [stat(["C5", "D5"]), stat(["C3"], ["F3"])]
    r = rc.compare_groups(two, wrong_second)
    assert r["notes_equal"] and r["pitches_found"] == 3
    r = rc.compare_groups(two, two[:1])  # a part lost in the back-conversion
    assert not r["notes_equal"] and not r["measures_equal"] and r["pitches_found"] == 2 and r["pitches"] == 4


def test_lmx_all_parts_end_to_end(tmp_path):
    """Two real parts -> lmx linearizer (all parts, no separator) -> check_one with mode all_parts and the part token counts."""
    import json
    import subprocess
    if not Path(rc.LMX_PYTHON).exists():
        import pytest
        pytest.skip("no lmx venv")
    xml, lmx = tmp_path / "a.musicxml", tmp_path / "a.lmx"
    piano_xml(xml)
    code = ("import sys,json,io,xml.etree.ElementTree as ET\n"
            "from lmx.linearization.Linearizer import Linearizer\n"
            "t=ET.parse(sys.argv[1]);lin=Linearizer(errout=io.StringIO());n=[]\n"
            "for p in t.getroot().findall('part'):\n b=len(lin.output_tokens);lin.process_part(p);n.append(len(lin.output_tokens)-b)\n"
            "open(sys.argv[2],'w').write(' '.join(lin.output_tokens));print(json.dumps(n))\n")
    sizes = json.loads(subprocess.run([rc.LMX_PYTHON, "-c", code, str(xml), str(lmx)], capture_output=True, text=True, check=True).stdout)
    assert len(sizes) == 2
    r = rc.check_one(("lmx", str(xml), str(lmx), {"mode": "all_parts", "part_tokens": sizes}))
    assert r["back_ok"], r
    assert r["notes_equal"] and r["measures_equal"] and r["pitches"] == 8 and r["pitches_found"] == 8
    wrong = rc.check_one(("lmx", str(xml), str(lmx), {"mode": "all_parts", "part_tokens": [sizes[0] + 1, sizes[1] - 1]}))
    assert not wrong["back_ok"] or not wrong["pitches_found"] == wrong["pitches"]
    bad = rc.check_one(("lmx", str(xml), str(lmx), {"mode": "all_parts", "part_tokens": [sizes[0]]}))
    assert not bad["back_ok"] and "lmx back" in bad["reason"]


def test_back_longer_than_original_is_not_equal():
    one = [stat(["C5"])]
    r = rc.compare_groups(one, one + [stat(["C3"])])
    assert not r["notes_equal"] and not r["measures_equal"] and r["pitches"] == 1 and r["pitches_found"] == 1


def test_kern_with_three_spines_comes_back(tmp_path):
    """3 spines (not accepted by ekern_to_musicxml) -> one part, 3 staves, every note back."""
    ek = "**ekern_1.0\t**ekern_1.0\t**ekern_1.0\n*clefF4\t*clefG2\t*clefG2\n*M4/4\t*M4/4\t*M4/4\n=1\t=1\t=1\n1C\t1c\t1e\n=\t=\t=\n*-\t*-\t*-\n"
    out = tmp_path / "b.musicxml"
    from train import kern_target as kt
    assert kt.ekern_to_musicxml(ek, tmp_path / "x.musicxml") == "not two spines"
    how = rc.ekern_any_to_musicxml(ek, out)
    assert out.exists(), how
    n, m, per, _ = rc.stats(rc.ET.parse(out).getroot().findall("part"))
    assert n == 3 and sum(sum(c.values()) for c in per) == 3


def test_rests_are_counted_apart_from_notes():
    """converter21 pads voices with filler rests and Sibelius invisible rests come back visible: a rest count must not make 'notes' differ."""
    def xml(n_rests):
        return ('<score-partwise><part id="P1"><measure number="1"><note><pitch><step>C</step><octave>5</octave></pitch><duration>4</duration></note>'
                + '<note><rest/><duration>4</duration></note>' * n_rests + '</measure></part></score-partwise>')
    a, b = (rc.stats(rc.ET.fromstring(xml(k)).findall("part")) for k in (1, 3))
    assert a[0] == b[0] == 1 and a[3] == 1 and b[3] == 3
    r = rc.compare(a, b)
    assert r["notes_equal"] and not r["rests_equal"] and r["pitches_found"] == 1


def test_summary_keeps_notes_and_notes_with_rests(tmp_path, monkeypatch):
    def more_rests(xml, work):
        text = xml.read_text()
        (work / "b.musicxml").write_text(text.replace("</measure>", '<note><rest/><duration>4</duration></note></measure>', 1))
        return work / "b.musicxml", xml, None
    r = rc.check_one(job(tmp_path, monkeypatch, more_rests))
    s = rc.summarise("kern", 1, [r])
    assert s["notes_match_rate"] == 1.0 and s["rests_match_rate"] == 0.0 and s["notes_and_rests_match_rate"] == 0.0
