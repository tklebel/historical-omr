"""eval/page_pipeline.py: stitching is lossless on synthetic systems, and the check rejects a planted missing system and a swapped order.
PAGE_PIPELINE_BREAK=1 replaces the checks with ones that accept everything: the planted-fault tests must then FAIL (shown 2026-11-09)."""
import os
import sys
from pathlib import Path

import cv2
import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval import page_pipeline as pp  # noqa: E402

if os.environ.get("PAGE_PIPELINE_BREAK"):
    pp.check_layout = lambda det: []
    pp.check_stitch = lambda det, texts, fmt: []


def kern_system(n_measures, key="*k[]", clef=("*clefF4", "*clefG2"), first_bar=1):
    head = ["**kern\t**kern", f"{clef[0]}\t{clef[1]}", f"{key}\t{key}", "*M4/4\t*M4/4", f"={first_bar}\t={first_bar}"]
    body = []
    for i in range(n_measures):
        body += ["4C\t4c", "4D\t4d", "4E\t4e", "4F\t4f", f"={first_bar + i + 1}\t={first_bar + i + 1}"]
    body[-1] = "==\t=="
    return "\n".join(head + body + ["*-\t*-"]) + "\n"


def lmx_system(n_measures, fifths=0):
    one = "measure key:fifths:%d time beats:4 beat-type:4 clef:G2 staff:1 C5 quarter D5 quarter E5 quarter F5 quarter"
    return " ".join(one % fifths if i == 0 else "measure C5 whole" for i in range(n_measures))


def abc_system(n_measures, key="C", unit="1/8"):
    return f"X:1\nM:4/4\nL:{unit}\nK:{key}\n" + " ".join("CDEF GABc |" for _ in range(n_measures)) + "\n"


def page_image(n_systems=4, pitch=300):
    img = np.full((1400, 1024), 255, np.uint8)
    for s in range(n_systems):
        y = 100 + s * pitch
        for st in range(2):
            for line in range(5):
                cv2.line(img, (80, y + st * 90 + line * 10), (960, y + st * 90 + line * 10), 0, 1)
        cv2.line(img, (80, y), (80, y + 130), 0, 2)
        for x in (300, 520, 740, 960):
            cv2.line(img, (x, y), (x, y + 130), 0, 2)
    return img


def test_kern_stitch_is_one_page():
    text = pp.stitch([kern_system(2), kern_system(3, first_bar=3)], "kern")
    lines = text.splitlines()
    assert lines[0] == "**kern\t**kern" and lines[-1] == "*-\t*-"
    assert sum(l.startswith("**") for l in lines) == 1 and sum(l.startswith("*-") for l in lines) == 1
    assert pp.count_measures(text, "kern") == 5
    assert "==\t==" not in "\n".join(lines[:-2])          # only the very last barline may be final
    assert sum(l.startswith("*clef") for l in lines) == 1  # the repeated clef of system 2 is dropped
    assert not any(c[1:].isdigit() for l in lines if l.startswith("=") for c in l.split("\t"))   # barline numbers removed


def test_kern_key_change_is_kept():
    text = pp.stitch([kern_system(1), kern_system(1, key="*k[f#]")], "kern")
    assert text.count("*k[f#]") == 2 and "*k[]" in text


def test_kern_system_that_reopens_split_spines():
    """A cut inside a split spine: piece 1 ends with `*v`, piece 2 opens with `*^` (found by the lieder floor)."""
    a = "**kern\t**kern\n*clefF4\t*clefG2\n=1\t=1\n*\t*^\n4C\t4c\t4e\n=\t=\t=\n*\t*v\t*v\n*-\t*-\n"
    b = "**kern\t**kern\n*clefF4\t*clefG2\n*\t*^\n4D\t4d\t4f\n=\t=\t=\n*\t*v\t*v\n=\t=\n*-\t*-\n"
    out = pp.stitch([a, b], "kern")
    assert pp.count_measures(out, "kern") == 2 and out.count("*^") == 2 and out.count("*clefF4") == 1


def test_kern_spine_mismatch_raises():
    three = kern_system(1).replace("\t", "\t").replace("**kern\t**kern", "**kern\t**kern\t**kern")
    with pytest.raises(pp.Mismatch):
        pp.stitch([kern_system(1), three], "kern")


def test_lmx_stitch_drops_repeated_head_keeps_change():
    a, b = lmx_system(2), lmx_system(2)
    out = pp.stitch([a, b], "lmx")
    assert out.split().count("measure") == 4 and out.count("key:fifths:0") == 1 and out.count("clef:G2") == 1
    out = pp.stitch([lmx_system(1), lmx_system(1, fifths=2)], "lmx")
    assert "key:fifths:2" in out and "key:fifths:0" in out


def test_lmx_one_staff_part_clef_has_no_staff_token():
    """Found by the quartet floor: a one-staff part writes `clef:G2` without `staff:1`; the repeated clef must still be dropped."""
    a = "measure key:fifths:0 clef:G2 C5 voice:1 quarter"
    out = pp.stitch([a, a], "lmx")
    assert out.count("clef:G2") == 1 and out.split().count("measure") == 2


def test_lmx_parts_are_merged_per_part_and_count_must_match():
    s = lmx_system(1) + pp.PART_SEP + lmx_system(1)
    out = pp.stitch([s, s], "lmx")
    parts = out.split(pp.PART_SEP)
    assert len(parts) == 2 and all(p.split().count("measure") == 2 for p in parts)
    with pytest.raises(pp.Mismatch):
        pp.stitch([s, lmx_system(1)], "lmx")


def test_abc_stitch_inline_field_change():
    out = pp.stitch([abc_system(2), abc_system(1, unit="1/16")], "abc")
    assert out.count("K:") == 1 and "[L:1/16]" in out and out.count("|") == 3
    assert pp.count_measures(out, "abc") == 3


def test_detector_on_synthetic_page():
    det = pp.detect(page_image())
    assert [len(s["bars"]) for s in det["systems"]] == [4, 4, 4, 4]
    assert all(s["n_staves"] == 2 for s in det["systems"])
    assert pp.check_layout(det) == []
    assert len(pp.crop_images(det)) == 4


def systems_of(det):
    return [len(s["bars"]) for s in det["systems"]]


def test_planted_missing_system_is_rejected():
    det = pp.detect(page_image())
    assert pp.check_layout(det) == []
    det["systems"] = det["systems"][:1] + det["systems"][2:]       # system 1 of 4 lost by the detector
    assert any("gap" in w for w in pp.check_layout(det))
    full = pp.detect(page_image())
    texts = [kern_system(4)] * 4
    assert pp.check_stitch(full, texts, "kern") == []
    assert any(w.startswith("texts_3_systems_4") for w in pp.check_stitch(full, texts[:1] + texts[2:], "kern"))   # a text lost


def test_planted_swap_is_rejected():
    det = pp.detect(page_image())
    swapped = pp.detect(page_image())
    swapped["systems"][1], swapped["systems"][2] = swapped["systems"][2], swapped["systems"][1]
    assert any("out_of_order" in w for w in pp.check_layout(swapped))
    # texts swapped between two systems with different measure counts
    det["systems"][1]["bars"] = det["systems"][1]["bars"][:2]
    texts = [kern_system(4), kern_system(2), kern_system(4), kern_system(4)]
    assert pp.check_stitch(det, texts, "kern") == []
    texts[1], texts[2] = texts[2], texts[1]
    assert any("measures" in w for w in pp.check_stitch(det, texts, "kern"))


def test_known_blind_spot_equal_swap_is_not_detected():
    """Two systems with the same measure count and header cannot be told apart by any check on counts: documented in the report."""
    det = pp.detect(page_image())
    a, b = kern_system(4), kern_system(4).replace("4C", "4G")
    assert pp.check_stitch(det, [a, b, a, a], "kern") == pp.check_stitch(det, [b, a, a, a], "kern") == []
