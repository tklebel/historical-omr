"""Scan-style degradation (stage 1c, issue #33): image only, ranges as in docs/CONSTANTS.md, deterministic per seed."""
import sys
from pathlib import Path

import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "train"))
import degrade as D  # noqa: E402

H, W = 300, 900
STAFF_ROWS = [120 + 14 * k for k in range(5)]


def clean_line():
    img = np.full((H, W), 255, np.uint8)
    for r in STAFF_ROWS:
        img[r:r + 2, 20:W - 20] = 0
    img[130:150, 400:410] = 0
    return img


def test_off_returns_same_pixels():
    img = clean_line()
    assert np.array_equal(D.degrade(img, np.random.default_rng(0), mode="none"), img)


def test_page_look_changes_pixels_keeps_shape_and_type():
    img = clean_line()
    out = D.degrade(img, np.random.default_rng(0), mode="page")
    assert out.shape == img.shape and out.dtype == np.uint8
    assert np.abs(out.astype(int) - img.astype(int)).mean() > 3, "look barely changes the pixels"


def test_same_seed_same_output_other_seed_other_output():
    img = clean_line()
    a = D.degrade(img, np.random.default_rng(1), mode="page")
    assert np.array_equal(a, D.degrade(img, np.random.default_rng(1), mode="page"))
    assert not np.array_equal(a, D.degrade(img, np.random.default_rng(2), mode="page"))


def test_staff_still_visible_after_page_look():
    for seed in range(30):
        out = D.degrade(clean_line(), np.random.default_rng(seed), mode="page").astype(float)
        rows = out[:, 100:800].mean(1)
        assert np.sort(rows)[:20].mean() < rows.mean() - 20, f"seed {seed}: staff lines washed out"


def test_drawn_strengths_inside_written_ranges_and_cover_them():
    draws = [D.draw_params(np.random.default_rng(s)) for s in range(400)]
    for k, (lo, hi) in D.AGE_RANGES.items():
        vals = np.array([d[k] for d in draws])
        assert vals.min() >= lo and vals.max() <= hi, k
        assert vals.max() - vals.min() > 0.8 * (hi - lo), f"{k}: draws cover under 80% of the range"


def test_ranges_in_constants_file_match_code():
    import json, re
    block = json.loads(re.search(r"```json\n(.*?)\n```", (ROOT / "docs/CONSTANTS.md").read_text(), re.S).group(1))
    assert {k: tuple(v) for k, v in block["degrade"]["AGE_RANGES"].items()} == D.AGE_RANGES


def test_age_share_zero_and_one():
    img = clean_line()
    assert all(np.array_equal(D.maybe_degrade(img, np.random.default_rng(s), 0.0, "page"), img) for s in range(20))
    assert all(not np.array_equal(D.maybe_degrade(img, np.random.default_rng(s), 1.0, "page"), img) for s in range(20))


def test_age_share_half_is_about_half():
    img = clean_line()
    n = sum(not np.array_equal(D.maybe_degrade(img, np.random.default_rng(s), 0.5, "page"), img) for s in range(400))
    assert 160 <= n <= 240


def test_unknown_mode_fails_loudly():
    with pytest.raises(ValueError):
        D.degrade(clean_line(), np.random.default_rng(0), mode="sepia")


def test_train_smt_age_none_is_bit_identical_and_age_on_changes_pixels(tmp_path):
    import cv2
    import train_smt as T
    p = str(tmp_path / "l.png")
    cv2.imwrite(p, clean_line())
    base = T.load_image(p, 1.4)
    assert np.array_equal(T.load_image(p, 1.4, ("none", 0.0)), base)
    np.random.seed(5)
    aged = T.load_image(p, 1.4, ("page", 1.0))
    assert aged.shape == base.shape and not np.array_equal(aged, base)


def test_words_never_touch_the_music(monkeypatch):
    """Found reading the first 29 rendered lines (tmp/audit_1c): words sat on beams. Rotation and blur are switched off so the
    test is exact: every pixel the words add lies in rows with no music, stems and tips included."""
    monkeypatch.setitem(D.AGE_RANGES, "rotation_deg", (0.0, 0.0))
    monkeypatch.setitem(D.AGE_RANGES, "blur_frac", (0.0, 0.0))
    monkeypatch.setitem(D.AGE_RANGES, "bleed_frac", (0.0, 0.0))
    monkeypatch.setitem(D.AGE_RANGES, "neighbour_ink_prob", (0.0, 0.0))
    img = clean_line()
    img[60:64, 300:600] = 0       # a beam high above the staff and a stem low below it, as in the real lines
    img[236:240, 100:300] = 0
    img[100:103, 50:52] = 0       # a 3-row tip
    content = np.where((img < 128).sum(1) > 0)[0]
    top, bot = content.min(), content.max()
    seen = 0
    for s in range(60):
        page = D.degrade(img, np.random.default_rng(s), mode="page")
        text = D.degrade(img, np.random.default_rng(s), mode="page+text")
        new_rows = np.where((text.astype(int) < page.astype(int) - 40).any(1))[0]
        seen += len(new_rows) > 0
        assert not ((new_rows >= top - 1) & (new_rows <= bot + 1)).any(), f"seed {s}: words reach the music rows"
    assert seen > 40, "words were rarely drawn"


def test_words_do_not_overlap_each_other():
    """Found in the same reading: 'Allegro' printed over 'ritard.'."""
    for s in range(200):
        boxes = D.place_words(300, 900, 120, 190, np.random.default_rng(s))
        for a in range(len(boxes)):
            for b in range(a + 1, len(boxes)):
                (x0, y0, x1, y1), (u0, v0, u1, v1) = boxes[a][:4], boxes[b][:4]
                assert x1 <= u0 or u1 <= x0 or y1 <= v0 or v1 <= y0, (s, boxes[a], boxes[b])


# --- T194: the OLiMPiC operation list (degrade_olimpic) ---
def test_olimpic_list_same_seed_same_output_shape_kept():
    img = clean_line()
    a = D.degrade_olimpic(img, np.random.default_rng(3))
    assert a.shape == img.shape and a.dtype == np.uint8
    assert np.array_equal(a, D.degrade_olimpic(img, np.random.default_rng(3)))


def test_olimpic_list_each_operation_fires_and_ink_stays_darker_than_paper_on_average():
    img = clean_line()
    outs = [D.degrade_olimpic(img, np.random.default_rng(s)) for s in range(200)]
    changed = sum(not np.array_equal(o, img) for o in outs)
    assert 150 < changed <= 200                       # P(no op of 8 fires) = 1/256
    assert any(o.max() < 200 for o in outs)           # a negative brightness shift occurred
    assert any((o[:20] < 128).any() for o in outs)    # global negation made a dark pixel in the blank top rows
    assert np.mean([o[STAFF_ROWS].mean() < o[:100].mean() for o in outs]) > 0.9


def test_olimpic_list_does_not_change_page_mode_and_paper_patch_is_used(tmp_path):
    from PIL import Image
    img = clean_line()
    before = D.degrade(img, np.random.default_rng(1), mode="page")
    Image.fromarray(np.random.default_rng(0).integers(150, 220, (90, 90)).astype(np.uint8)).save(tmp_path / "bg.png")
    out = D.degrade_olimpic(img, np.random.default_rng(5), bg_files=[tmp_path / "bg.png"], p=0.0)   # p=0: no op, texture only
    assert out[:50].std() > 3 and out[:50].mean() < 255   # the blank paper now carries the patch texture
    assert (out[STAFF_ROWS] < 128).any()                  # ink still dark
    assert np.array_equal(before, D.degrade(img, np.random.default_rng(1), mode="page"))
