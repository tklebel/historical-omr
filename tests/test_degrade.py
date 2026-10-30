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
    assert out.shape == img.shape and out.dtype == np.uint8 and not np.array_equal(out, img)


def test_same_seed_same_output_other_seed_other_output():
    img = clean_line()
    a = D.degrade(img, np.random.default_rng(1), mode="page")
    assert np.array_equal(a, D.degrade(img, np.random.default_rng(1), mode="page"))
    assert not np.array_equal(a, D.degrade(img, np.random.default_rng(2), mode="page"))


def test_staff_still_visible_after_page_look():
    out = D.degrade(clean_line(), np.random.default_rng(3), mode="page").astype(float)
    rows = out[:, 100:800].mean(1)
    dark = np.sort(rows)[:20].mean()
    assert dark < rows.mean() - 25, "staff lines washed out"


def test_drawn_strengths_inside_written_ranges():
    for s in range(200):
        p = D.draw_params(np.random.default_rng(s))
        for k, (lo, hi) in D.AGE_RANGES.items():
            assert lo <= p[k] <= hi, (k, p[k])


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


def test_words_never_touch_the_music():
    """Found reading the first 29 rendered lines (tmp/audit_1c): words sat on beams."""
    img = clean_line()
    img[60:64, 300:600] = 0       # a beam high above the staff and a stem low below it, as in the real lines
    img[236:240, 100:300] = 0
    content = np.where((img < 128).sum(1) > 2)[0]
    top, bot = content.min(), content.max()
    for s in range(60):
        page = D.degrade(img, np.random.default_rng(s), mode="page")
        text = D.degrade(img, np.random.default_rng(s), mode="page+text")
        new_rows = np.where((text.astype(int) < page.astype(int) - 60).any(1))[0]
        assert len(new_rows), f"seed {s}: no words"
        assert not ((new_rows > top - 3) & (new_rows < bot + 3)).any(), f"seed {s}: words reach the staff rows"


def test_words_do_not_overlap_each_other():
    """Found in the same reading: 'Allegro' printed over 'ritard.'."""
    for s in range(200):
        boxes = D.place_words(300, 900, 120, 190, np.random.default_rng(s))
        for a in range(len(boxes)):
            for b in range(a + 1, len(boxes)):
                (x0, y0, x1, y1), (u0, v0, u1, v1) = boxes[a][:4], boxes[b][:4]
                assert x1 <= u0 or u1 <= x0 or y1 <= v0 or v1 <= y0, (s, boxes[a], boxes[b])
