"""Joining Audiveris movement files into one page must keep every part the same length: a part absent from a movement
is padded with empty measures for it (found 2026-10-11: 18/112 Polish and 6/252 Quartets pages had parts of unequal
length, which both kern converters refuse and which shifts later measures in time)."""
import xml.etree.ElementTree as ET
import zipfile

from eval.run_audiveris import join_movements


def mxl(path, parts):
    """parts: {part_id: n_measures}"""
    plist = "".join(f'<score-part id="{p}"><part-name>{p}</part-name></score-part>' for p in parts)
    body = "".join(f'<part id="{p}">' + "".join(f'<measure number="{i + 1}"><note><pitch><step>C</step><octave>4</octave></pitch>'
                                                 f'<duration>1</duration></note></measure>' for i in range(n)) + "</part>"
                   for p, n in parts.items())
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("META-INF/container.xml", '<container><rootfiles><rootfile full-path="s.xml"/></rootfiles></container>')
        z.writestr("s.xml", f"<score-partwise><part-list>{plist}</part-list>{body}</score-partwise>")
    return path


def lengths(out):
    root = ET.parse(out).getroot()
    return {p.get("id"): [int(m.get("number")) for m in p.findall("measure")] for p in root.findall("part")}


def test_part_missing_from_a_movement_is_padded(tmp_path):
    a = mxl(tmp_path / "x.mvt1.mxl", {"P1": 3, "P2": 3})
    b = mxl(tmp_path / "x.mvt2.mxl", {"P1": 2})
    join_movements([a, b], tmp_path / "o.xml")
    got = lengths(tmp_path / "o.xml")
    assert got == {"P1": [1, 2, 3, 4, 5], "P2": [1, 2, 3, 4, 5]}


def test_part_appearing_later_gets_leading_empty_measures(tmp_path):
    a = mxl(tmp_path / "x.mvt1.mxl", {"P1": 2})
    b = mxl(tmp_path / "x.mvt2.mxl", {"P1": 1, "P2": 1})
    join_movements([a, b], tmp_path / "o.xml")
    got = lengths(tmp_path / "o.xml")
    assert got["P1"] == [1, 2, 3] and got["P2_mvt2"] == [1, 2, 3]
    p2 = ET.parse(tmp_path / "o.xml").getroot().find("part[@id='P2_mvt2']").findall("measure")
    assert [len(m.findall("note")) for m in p2] == [0, 0, 1]


def test_equal_movements_are_unchanged_in_length(tmp_path):
    a = mxl(tmp_path / "x.mvt1.mxl", {"P1": 2, "P2": 2})
    b = mxl(tmp_path / "x.mvt2.mxl", {"P1": 2, "P2": 2})
    join_movements([a, b], tmp_path / "o.xml")
    assert lengths(tmp_path / "o.xml") == {"P1": [1, 2, 3, 4], "P2": [1, 2, 3, 4]}
