"""ops/convert_sources.py: failures are counted as failures, an unreadable file does not abort a run, a rerun does no work.
Run with .venv/bin/python -m pytest tests/test_convert_sources.py"""
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops"))
import convert_sources as cs  # noqa: E402


def piano_xml(path):
    import music21 as m21
    score = m21.stream.Score()
    parts = []
    for clef, pitch in ((m21.clef.TrebleClef(), "C5"), (m21.clef.BassClef(), "C3")):
        p = m21.stream.PartStaff()
        p.insert(0, m21.instrument.Piano())
        p.append(clef)
        for _ in range(4):
            p.append(m21.note.Note(pitch, type="whole"))
        parts.append(p)
        score.insert(0, p)
    score.insert(0, m21.layout.StaffGroup(parts, symbol="brace"))
    score.write("musicxml", fp=str(path))


def make_source(tmp_path, files):
    out = tmp_path / "converted"
    (out / "xml").mkdir(parents=True)
    for name, content in files.items():
        if content == "piano":
            piano_xml(out / "xml" / name)
        elif content is not None:
            (out / "xml" / name).write_text(content)
    return tmp_path / "raw", out


def rows_of(out):
    return {r["input"]: r for r in map(json.loads, (out / "results.jsonl").read_text().splitlines())}


def test_failed_conversion_is_a_failure(tmp_path):
    raw, out = make_source(tmp_path, {"good.musicxml": "piano", "garbage.musicxml": "<score-partwise/>"})
    s = cs.run_source("t", raw, out, workers=1)
    rows = rows_of(out)
    assert rows["good.musicxml"]["status"] == "ok" and rows["good.musicxml"]["kern_tokens"] > 0 and rows["good.musicxml"]["lmx_tokens"] > 0
    assert rows["garbage.musicxml"]["status"] == "failed" and rows["garbage.musicxml"]["reason"]
    assert not (out / "kern" / "garbage.ekern").exists() and not (out / "lmx" / "garbage.lmx").exists()
    assert s["to_kern"] == 1 and s["to_lmx"] == 1 and s["status"] == {"ok": 1, "failed": 1}


def test_unreadable_file_does_not_abort(tmp_path):
    raw, out = make_source(tmp_path, {"a.musicxml": "piano", "z.musicxml": "piano"})
    (out / "xml" / "m.musicxml").mkdir()  # reading a directory raises IsADirectoryError
    s = cs.run_source("t", raw, out, workers=1)
    rows = rows_of(out)
    assert rows["m.musicxml"]["status"] == "unreadable" and rows["a.musicxml"]["status"] == rows["z.musicxml"]["status"] == "ok"
    assert s["rows"] == 3


def test_rerun_skips_done_and_redoes_a_torn_row(tmp_path):
    raw, out = make_source(tmp_path, {"a.musicxml": "piano", "b.musicxml": "piano"})
    cs.run_source("t", raw, out, workers=1)
    assert cs.run_source("t", raw, out, workers=1)["new_this_run"] == 0
    lines = (out / "results.jsonl").read_text().splitlines()
    (out / "results.jsonl").write_text(lines[0] + "\n" + lines[1][:20])  # crash mid-write of the last row
    s = cs.run_source("t", raw, out, workers=1)
    assert s["new_this_run"] == 1 and len(rows_of(out)) == 2


def test_raw_route_makes_musicxml_first(tmp_path):
    raw, out = tmp_path / "raw", tmp_path / "converted"
    raw.mkdir()
    piano_xml(raw / "p.musicxml")
    (raw / "notes.xml").write_text("<html/>")  # a plain .xml that is not MusicXML is not an input
    s = cs.run_source("t", raw, out, workers=1)
    assert s["rows"] == 1 and rows_of(out)["p.musicxml"]["status"] == "ok" and (out / "xml" / "p.musicxml.musicxml").exists()
