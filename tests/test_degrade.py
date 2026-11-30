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


def v2_line():
    """Two staves at staff space 14 px, filled noteheads on lines and in spaces, stems, a dot: a small piano line."""
    import cv2
    img = np.full((260, 900), 255, np.uint8)
    for top in (40, 160):
        for k in range(5):
            img[top + 14 * k: top + 14 * k + 2, 20:880] = 0
        for i, x in enumerate(range(80, 840, 60)):
            y = top + 7 * (i % 9)
            cv2.ellipse(img, (x, y), (8, 6), -20, 0, 360, 0, -1)
            img[y - 40: y, x + 7: x + 9] = 0
            if i % 3 == 0:
                img[y - 2: y + 2, x + 16: x + 19] = 0
    return img


def test_v2_staff_geometry_finds_the_staff():
    lines, sp, thick = D.staff_geometry(v2_line() < 128)
    assert sp == pytest.approx(14, abs=0.5) and thick == pytest.approx(2, abs=0.5)
    assert lines[40:42, 20:880].all() and not lines[100:158].any() and not lines[:, :20].any()


def test_v2_deterministic_uint8_never_larger():
    img = v2_line()
    a = D.degrade_v2(img, np.random.default_rng(4))
    assert a.dtype == np.uint8 and a.shape[0] <= img.shape[0] and a.shape[1] <= img.shape[1]
    assert np.array_equal(a, D.degrade_v2(img, np.random.default_rng(4)))
    assert not np.array_equal(a, D.degrade_v2(img, np.random.default_rng(5)))


def test_v2_scales_large_lines_to_work_staff_space():
    import cv2
    big = cv2.resize(v2_line(), None, fx=2, fy=2, interpolation=cv2.INTER_NEAREST)
    out = D.degrade_v2(big, np.random.default_rng(0), {})
    assert out.shape[0] == pytest.approx(big.shape[0] * D.WORK_SP / 28, abs=2)


def test_v2_draws_inside_ranges_and_force_checks_them():
    for s in range(300):
        for op, sizes in D.draw_v2(np.random.default_rng(s)).items():
            for k, v in sizes.items():
                lo, hi = D.V2[op][1][k]
                assert lo <= v <= hi, (op, k, v)
    with pytest.raises(ValueError):
        D.draw_v2(np.random.default_rng(0), {"symbol_shift": {"dy": 0.4}})
    plan = D.draw_v2(np.random.default_rng(0), {op: None for op in D.V2} | {"rotation": {"deg": 0.5}})
    assert plan == {"rotation": {"deg": 0.5}}


def test_v2_symbol_shift_keeps_pitch_and_symbols():
    """Each notehead moves at most 0.12 staff spaces up or down (one pitch step is 0.5), and no symbol merges or splits."""
    import cv2
    img = v2_line()
    off = {op: None for op in D.V2}
    _, sp, _ = D.staff_geometry(img < 128)
    def heads(a):   # a 5x5 opening keeps the noteheads and drops the 2-px lines, stems and dots
        ink = (a < 128).astype(np.uint8)
        n, _, st, cen = cv2.connectedComponentsWithStats(cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8)))
        return sorted(map(tuple, cen[1:][st[1:, cv2.CC_STAT_AREA] > 40]))
    before = heads(img)
    moved = 0
    for s in range(20):
        rng = np.random.default_rng(s)
        out = D.degrade_v2(img, rng, D.draw_v2(rng, off | {"symbol_shift": {"dy": 0.12, "dx": 0.25}}))
        after = np.array(heads(out))
        assert len(after) == len(before), f"seed {s}: {len(before)} noteheads became {len(after)}"
        for x0, y0 in before:
            x1, y1 = after[np.argmin(np.hypot(after[:, 0] - x0, after[:, 1] - y0))]
            assert abs(y1 - y0) <= 0.12 * sp + 3 and abs(x1 - x0) <= 0.25 * sp + 3, (s, x0, y0, x1, y1)   # +3: a head touching a line
            moved += abs(y1 - y0) > 0.5
    assert moved > 20, "symbols were rarely moved"


def test_v2_every_operation_runs_alone_and_changes_the_line():
    img = (v2_line() * 0.7 + 40).astype(np.uint8)   # grey paper and ink, so contrast and bitonal have something to change
    off = {op: None for op in D.V2}
    clean = D.degrade_v2(img, np.random.default_rng(0), {})
    for op in D.V2:
        rng = np.random.default_rng(1)
        out = D.degrade_v2(img, rng, D.draw_v2(rng, off | {op: {k: hi for k, (lo, hi) in D.V2[op][1].items()}}))
        assert (out.shape == clean.shape or op == "neighbour_ink") and not np.array_equal(out[: clean.shape[0]], clean), op


def test_train_smt_age_v2_changes_pixels_and_keeps_model_height(tmp_path):
    import cv2
    import train_smt as T
    p = str(tmp_path / "l.png")
    cv2.imwrite(p, v2_line())
    np.random.seed(2)
    aged = T.load_image(p, 1.0, ("v2", 1.0))
    assert aged.shape[0] == T.HEIGHT and not np.array_equal(aged, T.load_image(p, 1.0))


def test_v2_move_symbols_moves_every_pixel_of_a_symbol_together_and_refuses_collisions():
    import cv2
    ink = np.zeros((60, 80), np.float32)
    ink[20:30, 10:20] = 1          # symbol 1
    ink[20:30, 23:33] = 1          # symbol 2, 3 px to the right of symbol 1
    n, lab, stats, _ = cv2.connectedComponentsWithStats((ink > 0.5).astype(np.uint8))
    for s in range(200):
        out, out_lab = D._move_symbols(ink, lab, stats, np.random.default_rng(s), 2.0, 4.0)
        assert out.sum() == ink.sum() and (out_lab > 0).sum() == (lab > 0).sum()
        for k in (1, 2):
            ys0, xs0 = np.nonzero(lab == k)
            ys1, xs1 = np.nonzero(out_lab == k)
            dy, dx = ys1.min() - ys0.min(), xs1.min() - xs0.min()
            assert abs(dy) <= 2 and abs(dx) <= 4 and np.array_equal(ys1 - dy, ys0) and np.array_equal(xs1 - dx, xs0)
        assert out_lab[out > 0.5].min() > 0 and not ((out_lab == 1)[:, :-1] & (out_lab == 2)[:, 1:]).any(), "symbols touch"



def test_v2_neighbour_ink_brings_staff_lines_not_only_barlines():
    """Found in the viewer: the strip came from the middle of the line (between the staves), so the edges got barlines
    without staff lines. Now the top edge carries the bottom of the lower staff and the bottom edge the top of the upper one."""
    import cv2
    img = np.full((360, 900), 255, np.uint8)
    for top in (60, 240):                            # a grand staff: two staves with a wide gap, as in the real lines
        for k in range(5):
            img[top + 14 * k: top + 14 * k + 2, 20:880] = 0
    img[60:298, 450:452] = 0                         # a barline through both staves and the gap between them
    rng = np.random.default_rng(0)
    plan = D.draw_v2(rng, dict.fromkeys(D.V2) | {"neighbour_ink": {"height": 0.12}})
    out = D.degrade_v2(img, rng, plan)
    sh = int(img.shape[0] * 0.12)
    assert out.shape[0] == img.shape[0] + 2 * sh, "the neighbour strips go into new margin rows"
    assert np.array_equal(out[sh:-sh] < 128, img < 128), "the line's own ink is not covered"
    for edge in (out[:sh], out[-sh:]):
        long_rows = cv2.morphologyEx((edge < 128).astype(np.uint8), cv2.MORPH_OPEN, np.ones((1, 301), np.uint8)).any(1)
        assert long_rows.sum() >= 2, "no staff lines in the neighbour strip"


def test_v2_operations_combine():
    """Each line gets several operations at once, and every pair of operations occurs together in some draws."""
    plans = [set(D.draw_v2(np.random.default_rng(s))) for s in range(3000)]
    counts = np.array([len(p) for p in plans])
    assert counts.mean() > 8 and counts.min() >= 2
    ops = list(D.V2)
    missing = [(a, b) for i, a in enumerate(ops) for b in ops[i + 1:] if not any(a in p and b in p for p in plans)]
    assert not missing, missing


def test_v2_empty_plan_keeps_every_ink_pixel():
    """Found by the neighbour test: an even closing kernel dropped the top row of some symbol pieces in every call."""
    img = np.full((360, 900), 255, np.uint8)
    for top in (60, 240):
        for k in range(5):
            img[top + 14 * k: top + 14 * k + 2, 20:880] = 0
    img[60:298, 450:452] = 0
    for line in (img, v2_line()):
        assert np.array_equal(D.degrade_v2(line, np.random.default_rng(0), {}) < 128, line < 128)
