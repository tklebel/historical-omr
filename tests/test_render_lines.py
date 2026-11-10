"""ops/render_lines.py: 4 staves stay 4 staves, a system under the note threshold is dropped, the same input gives the same ids.
Verovio route only (MuseScore needs Xvfb); run: .venv/bin/python -m pytest tests/test_render_lines.py"""
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ops"))
import render_lines as R  # noqa: E402


def score(n_parts: int, n_measures: int = 8) -> bytes:
    plist = "".join(f'<score-part id="P{p}"><part-name>Part {p}</part-name></score-part>' for p in range(1, n_parts + 1))
    steps = "CDEFGAB"
    body = ""
    for p in range(1, n_parts + 1):
        ms = ""
        for m in range(1, n_measures + 1):
            attrs = '<attributes><divisions>1</divisions><key><fifths>0</fifths></key><time><beats>4</beats><beat-type>4</beat-type></time><clef><sign>G</sign><line>2</line></clef></attributes>' if m == 1 else ""
            notes = "".join(f"<note><pitch><step>{steps[(m + k + p) % 7]}</step><octave>4</octave></pitch><duration>1</duration><voice>1</voice><type>quarter</type></note>" for k in range(4))
            ms += f'<measure number="{m}">{attrs}{notes}</measure>'
        body += f'<part id="P{p}">{ms}</part>'
    return f'<?xml version="1.0" encoding="UTF-8"?><score-partwise version="3.1"><part-list>{plist}</part-list>{body}</score-partwise>'.encode()


def run(xml, min_notes, cid="QmAAtest"):
    with tempfile.TemporaryDirectory() as d:
        return R.process_score(xml, cid, "verovio", min_notes, Path(d), strict=True)


def test_four_staves_kept():
    rows, c, _ = run(score(4), min_notes=1)
    assert rows, dict(c)
    for r in rows:
        assert r["ekern"].split("\n")[0] == "\t".join(["**ekern_1.0"] * 4)
        assert r["staves"] == 4 and r["lmx"] is None


def test_system_below_note_threshold_is_dropped():
    rows, c, _ = run(score(1), min_notes=10 ** 6)
    assert rows == [] and c["dropped_below_note_threshold"] > 0 and c["systems_candidates"] > 0
    rows, c, _ = run(score(1), min_notes=1)
    assert rows and c["dropped_below_note_threshold"] == 0


def test_same_input_same_ids():
    a, _, _ = run(score(1), 1)
    b, _, _ = run(score(1), 1)
    assert [r["id"] for r in a] == [r["id"] for r in b] and [r["ekern"] for r in a] == [r["ekern"] for r in b]
    assert a[0]["lmx"].startswith("measure")
