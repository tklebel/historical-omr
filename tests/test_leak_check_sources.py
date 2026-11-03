"""Planted case for ops/leak_check_sources.py: an eval answer transposed by a major third with its first measure
dropped must be excluded; an unrelated file must not. LEAK_CHECK_DISABLE=1 turns the check off (shows the test failing)."""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import music21  # noqa: E402
from ops import leak_check_sources as lc  # noqa: E402

ANSWER = ROOT / "data" / "eval" / "musicorpus-test" / "gt" / "p000.musicxml"


def plant(dst: Path):
    s = music21.converter.parse(str(ANSWER)).transpose("M3")
    for part in s.parts:
        ms = list(part.getElementsByClass("Measure"))
        part.remove(ms[0])
    s.write("musicxml", fp=str(dst))


def unrelated(dst: Path):
    import random
    random.seed(7)
    st = music21.stream.Stream()
    for _ in range(300):
        st.append(music21.note.Note(random.randint(48, 84)))
    st.write("musicxml", fp=str(dst))


def test_planted_excluded_unrelated_kept(tmp_path):
    xml = tmp_path / "src" / "xml"
    xml.mkdir(parents=True)
    plant(xml / "planted.musicxml")
    unrelated(xml / "other.musicxml")
    (xml / "broken.musicxml").write_text("not xml")
    lc.CHECK_ENABLED = not os.environ.get("LEAK_CHECK_DISABLE")
    out = lc.run("src", workers=2, root=tmp_path)
    assert "planted.musicxml" in out["excluded"], out["excluded"]
    assert "other.musicxml" not in out["excluded"]
    assert out["excluded"]["broken.musicxml"] == "unparsable" and out["n_unparsable"] == 1
    assert json.loads((tmp_path / "src" / "leak_check.json").read_text())["n_files"] == 3
