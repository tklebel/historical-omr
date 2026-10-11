import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "eval"))
convert_abc = pytest.importorskip("convert_abc")

if not convert_abc.MSCORE.exists():
    pytest.skip("MuseScore 3.6.2 not unpacked under data/tools (see STATE #21 converter)", allow_module_level=True)

ABC = """X:1
T:<|text|>
%%score { ( 1 ) | ( 2 ) }
L:1/8
M:4/4
K:C
V:1 treble nm="<|text|>"
V:2 bass
V:1
 CDEF GABc | c8 |] %2
V:2
 C,8 | C,8 |] %2"""


@pytest.fixture(scope="module")
def display():
    xvfb, d = convert_abc.start_display()
    yield d
    xvfb.terminate()
    xvfb.wait(timeout=10)


def test_abc_goes_through_abc2xml_and_musescore(display, tmp_path):
    out = tmp_path / "p000.musicxml"
    assert convert_abc.convert(ABC, display, out) == "abc2xml+mscore"
    xml = out.read_text()
    assert "MuseScore 3.6.2" in xml   # the rewrite happened: abc2xml alone writes its own <software> tag
    assert xml.count("<note") == 11


def test_cleanup_crash_falls_back_to_raw_abc(display, tmp_path, monkeypatch):
    def crash(abc):
        raise IndexError("list index out of range")
    monkeypatch.setattr(convert_abc.legato_convert, "cleanup_abc", crash)
    how = convert_abc.convert(ABC, display, tmp_path / "p001.musicxml")
    assert how == "abc2xml+mscore (cleanup_abc failed, raw ABC used)"
