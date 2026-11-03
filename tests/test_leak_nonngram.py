"""Planted cases for ops/leak_nonngram.py: an exact copy with a changed header, a transposed copy, an unrelated file, the
answer embedded in a longer score, and a work-key match. Each must be caught by the rule meant for it, the unrelated file by none."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ops import leak_nonngram as L

NAMES = "CDEFGAB"


def xml(pitches, durs=None, title="Nocturne in E-flat", composer="Chopin, Frederic", header=True):
    """Tiny one-part score, one measure per 4 notes, divisions 2. pitches = MIDI list (naturals/sharps only)."""
    sharp = {0: ("C", 0), 1: ("C", 1), 2: ("D", 0), 3: ("D", 1), 4: ("E", 0), 5: ("F", 0), 6: ("F", 1), 7: ("G", 0), 8: ("G", 1), 9: ("A", 0), 10: ("A", 1), 11: ("B", 0)}
    durs = durs or [2] * len(pitches)
    body = ""
    for i in range(0, len(pitches), 4):
        notes = ""
        for p, d in zip(pitches[i:i + 4], durs[i:i + 4]):
            s, a = sharp[p % 12]
            notes += f"<note><pitch><step>{s}</step>{'<alter>1</alter>' if a else ''}<octave>{p // 12 - 1}</octave></pitch><duration>{d}</duration><voice>1</voice></note>"
        body += f'<measure number="{i // 4 + 1}"><attributes><divisions>2</divisions></attributes>{notes}</measure>'
    hdr = f"<work><work-title>{title}</work-title></work><identification><creator type=\"composer\">{composer}</creator></identification>" if header else ""
    return f'<?xml version="1.0"?><score-partwise version="3.1">{hdr}<part-list><score-part id="P1"/></part-list><part id="P1">{body}</part>' "</score-partwise>"


TUNE = [60, 62, 64, 60, 64, 65, 67, 67, 69, 67, 65, 64, 62, 60, 62, 55]      # 16 notes, 4 measures


def index(answer_xml, src="samples/1234567/p1-s1"):
    return L.Index([L.make_answer(answer_xml.encode(), "gt/a.musicxml", ["set/a"], src)])


def run(tmp_path, ix, text, name="cand.musicxml"):
    p = tmp_path / name
    p.write_text(text)
    return L.check_file(p, ix, name)["hits"]


def kinds(hits):
    return {h["kind"] for h in hits if not h.get("weak")}


def test_exact_copy_with_changed_header(tmp_path):
    ix = index(xml(TUNE, header=False))
    hits = run(tmp_path, ix, xml(TUNE, title="Something else", composer="Anon"))
    assert {"norm", "trans", "window"} <= kinds(hits)
    assert "sha" not in kinds(hits)            # header differs, so the bytes differ


def test_byte_identical_copy(tmp_path):
    assert "sha" in kinds(run(tmp_path, index(xml(TUNE)), xml(TUNE)))


def test_transposed_copy(tmp_path):
    hits = run(tmp_path, index(xml(TUNE, header=False)), xml([p + 5 for p in TUNE], header=False))
    assert "trans" in kinds(hits) and "norm" not in kinds(hits)
    assert any(h["kind"] == "window" and h["shift"] == 5 for h in hits)


def test_answer_embedded_in_longer_score(tmp_path):
    ans = TUNE[4:12]
    longer = [48, 50, 52, 53] + TUNE[:4] + ans + [40, 41, 43, 45]
    hits = run(tmp_path, index(xml(ans, header=False)), xml(longer, header=False))
    assert "window" in kinds(hits) and "norm" not in kinds(hits)


def test_unrelated_file_is_not_hit(tmp_path):
    other = [72, 70, 68, 66, 71, 69, 67, 65, 60, 61, 62, 63, 64, 65, 66, 67]
    assert kinds(run(tmp_path, index(xml(TUNE, header=False)), xml(other, title="Other piece", composer="Bach"))) == set()


def test_work_key_match(tmp_path):
    ix = index(xml(TUNE, title="Nocturne Op. 9 No. 2", composer="Chopin, Frederic"))
    hits = run(tmp_path, ix, xml([60, 61, 62, 63], title="Nocturne Op. 9 No. 2", composer="Frederic Chopin"))
    assert "workkey" in kinds(hits)


def test_origin_token_in_file_name(tmp_path):
    hits = run(tmp_path, index(xml(TUNE, header=False)), xml([61, 63, 65, 66], header=False), name="score_1234567.musicxml")
    assert "origin_token" in kinds(hits)


def test_short_answer_window_is_weak(tmp_path):
    short = TUNE[:4]
    hits = run(tmp_path, index(xml(short, header=False)), xml(TUNE, header=False))
    assert "window" not in kinds(hits) and any(h["kind"] == "window" and h["weak"] for h in hits)
