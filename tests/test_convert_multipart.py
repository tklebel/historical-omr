"""ops/convert_multipart.py (docs/MULTIPART.md): kern with any spine count, one-part fallback, LMX without a piano part, failures counted.
Run with .venv/bin/python -m pytest tests/test_convert_multipart.py"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops"))
import convert_multipart as mp  # noqa: E402


def parts_xml(path, instruments):
    """One <part> per instrument (not a piano, one staff each), 4 whole notes. music21 leaves out <voice>, which musicxml2hum needs."""
    import music21 as m21
    score = m21.stream.Score()
    for i, inst in enumerate(instruments):
        p = m21.stream.Part()
        p.insert(0, inst())
        p.append(m21.clef.TrebleClef() if i % 2 == 0 else m21.clef.BassClef())
        for _ in range(4):
            p.append(m21.note.Note("C5" if i % 2 == 0 else "C3", type="whole"))
        score.insert(0, p)
    score.write("musicxml", fp=str(path))


def run(tmp_path, files):
    import music21 as m21
    out = tmp_path / "converted"
    (out / "xml").mkdir(parents=True)
    for name, spec in files.items():
        if isinstance(spec, list):
            parts_xml(out / "xml" / name, [getattr(m21.instrument, i) for i in spec])
        else:
            (out / "xml" / name).write_text(spec)
    summary = mp.run_source_mp("t", tmp_path / "raw", out, workers=1)
    rows = {r["input"]: r for r in map(json.loads, (out / "results_mp.jsonl").read_text().splitlines())}
    return out, rows, summary


def test_kern_accepts_any_spine_count(tmp_path):
    out, rows, s = run(tmp_path, {"trio.musicxml": ["Violin", "Viola", "Violoncello"]})
    r = rows["trio.musicxml"]
    assert r["kern_ok"] and r["kern_spines"] == 3 and r["kern_tokens"] > 0
    header = (out / "kern_mp" / "trio.ekern").read_text().split("\n")[0]
    assert header == "\t".join(["**ekern_1.0"] * 3)
    assert not (out / "kern").exists() and not (out / "results.jsonl").exists()  # the earlier outputs are never written here
    assert s["kern_spines"] == {3: 1}


def test_one_part_one_staff_is_tried_not_refused(tmp_path):
    out, rows, _ = run(tmp_path, {"solo.musicxml": ["Flute"]})
    r = rows["solo.musicxml"]
    assert r["kern_ok"] and r["kern_spines"] == 1 and r["kern_voices_added"] == 4  # the voiceless notes would crash musicxml2hum
    assert r["lmx_ok"] and r["lmx_mode"] == "single" and r["status"] == "ok"


def test_lmx_without_piano_part_uses_all_parts_in_order(tmp_path):
    out, rows, _ = run(tmp_path, {"duo.musicxml": ["Violin", "Violoncello"]})
    r = rows["duo.musicxml"]
    toks = (out / "lmx_mp" / "duo.lmx").read_text().split()
    assert r["lmx_ok"] and r["lmx_mode"] == "all_parts" and len(r["lmx_part_tokens"]) == 2
    assert sum(r["lmx_part_tokens"]) == len(toks) == r["lmx_tokens"]
    first = r["lmx_part_tokens"][0]
    assert "clef:G2" in toks[:first] and "clef:F4" in toks[first:] and toks[:first].count("measure") == toks[first:].count("measure") == 4  # part 1 (treble) then part 2 (bass), 4 measures each


def test_failure_is_still_a_failure(tmp_path):
    out, rows, s = run(tmp_path, {"good.musicxml": ["Flute"], "garbage.musicxml": "<score-partwise/>"})
    r = rows["garbage.musicxml"]
    assert r["status"] == "failed" and r["reason"] and not r["kern_ok"] and not r["lmx_ok"]
    assert not (out / "kern_mp" / "garbage.ekern").exists() and not (out / "lmx_mp" / "garbage.lmx").exists()
    assert s["status"] == {"ok": 1, "failed": 1} and s["kern_mp_ok"] == 1 and s["lmx_mp_ok"] == 1 and sum(s["reasons"].values()) == 2


def test_transposing_part_keeps_written_pitch(tmp_path):
    """<transpose> (Clarinet in B) made musicxml2hum write concert pitch: written C5 came out as b-4 and never matched the MusicXML again."""
    import re
    import music21 as m21
    xml = tmp_path / "plain.musicxml"
    parts_xml(xml, [m21.instrument.Flute])
    text = xml.read_text()
    with_tr = re.sub(r"</attributes>", "<transpose><diatonic>-1</diatonic><chromatic>-2</chromatic></transpose></attributes>", text, count=1)
    assert with_tr != text
    out, rows, _ = run(tmp_path, {"clar.musicxml": with_tr})
    r = rows["clar.musicxml"]
    kern = (out / "kern_mp" / "clar.ekern").read_text()
    assert r["kern_ok"] and r["kern_transposes_removed"] == 1
    assert "1·cc" in kern and "b·-" not in kern and "ITr" not in kern  # written C5 = cc, not the sounding b-4


def test_rational_durations_longa_not_whole():
    """musicxml2hum writes a longa as 1%4; the first digits alone made it a whole note and 6/1 measures came out 1.5 wholes long."""
    hum = "**kern\n*clefG2\n*M6/1\n=1\n[1%4.F\n=2\n1%6c\n1%8d\n3%2e\n2%5f 4g\n=\n*-\n"
    ek = mp.humdrum_to_ekern_any(hum).split("\n")
    assert [l for l in ek if "·" in l] == ["00·.·F·[", "00·.·c", "000·d", "3%2·e", "2%5·f 4·g"]


def test_touching_merges_are_written_on_separate_lines():
    """Two staves merge their voices on the same line; musicxml2hum keeps the merges apart with a **dynam column between them. Dropping
    those columns leaves 4 touching *v, which humdrum reads as ONE merge of 4 spines."""
    rows = ["**kern\t**dynam\t**kern\t**dynam", "*^\t*\t*^\t*", "1c\t1d\t.\t1e\t1f\t.", "*v\t*v\t*\t*v\t*v\t*", "=1\t=1\t=1\t=1", "1g\t.\t1a\t.", "*-\t*-\t*-\t*-"]
    ek = mp.humdrum_to_ekern_any("\n".join(rows) + "\n").split("\n")
    assert [l.split("\t") for l in ek if "*v" in l] == [["*v", "*v", "*", "*"], ["*", "*v", "*v"]]
    assert len(ek[-3].split("\t")) == 2  # the data row after the merges: two spines again


def test_single_tremolo_stays_one_note(tmp_path):
    """musicxml2hum wrote a note with <tremolo type="single"> as a run of tied 32nd notes (pepi-frommelt 1139: 32 tied notes for one half note)."""
    import music21 as m21
    xml = tmp_path / "plain.musicxml"
    parts_xml(xml, [m21.instrument.Flute])
    text = xml.read_text()
    trem = text.replace("</note>", '<notations><ornaments><tremolo type="single">3</tremolo></ornaments></notations></note>', 1)
    assert trem != text
    out, rows, _ = run(tmp_path, {"plain.musicxml": text, "trem.musicxml": trem})
    assert rows["trem.musicxml"]["kern_tremolos_removed"] == 1 and rows["plain.musicxml"]["kern_tremolos_removed"] == 0
    assert (out / "kern_mp" / "trem.ekern").read_text() == (out / "kern_mp" / "plain.ekern").read_text()
