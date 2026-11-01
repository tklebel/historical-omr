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
