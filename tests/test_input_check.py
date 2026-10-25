"""Stage 1b input check must fail on each known bad shape and pass on a good one; select() loads the exclusion list once per source."""
import json
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "train"))
import input_check as C  # noqa: E402
import train_smt as T  # noqa: E402

W2I = json.load(open(T.VOCAB))["w2i"]
GOOD_TOKS = ["*clefF4", "<t>", "*clefG2", "<b>", "4", "c", "<t>", "4", "e"]
GOOD_IMG = np.where(np.arange(600)[None, :] % 9 == 0, 0, 255).astype(np.uint8).repeat(256, 0)


def test_good_example_passes():
    assert C.problems(GOOD_IMG, GOOD_TOKS, W2I) == []


def test_blank_image_fails():
    assert "image is blank or has no contrast" in C.problems(np.full((256, 600), 255, np.uint8), GOOD_TOKS, W2I)


def test_squeezed_wide_image_fails():
    assert "image squeezed to the 4096 width cap" in C.problems(np.zeros((256, 4096), np.uint8), GOOD_TOKS, W2I)


def test_unknown_token_fails():
    assert "target has a token outside the vocabulary" in C.problems(GOOD_IMG, GOOD_TOKS + ["<t>", "NOT_A_TOKEN"], W2I)


def test_overlong_target_fails():
    assert "target longer than the 1512-token window" in C.problems(GOOD_IMG, ["4"] * 1600, W2I)


def test_empty_target_fails():
    assert "empty target" in C.problems(GOOD_IMG, [], W2I)


def test_select_loads_exclusions_once_per_source(monkeypatch):
    calls = []
    real = T.excluded
    monkeypatch.setattr(T, "excluded", lambda s: calls.append(s) or real(s))
    T.select("pdmx-piano-norm:1", 10)
    assert calls == ["pdmx-piano-norm"]


def test_pdmx_staff_is_scaled_down_to_dev_size(tmp_path):
    import cv2
    p = str(tmp_path / "a.png"); cv2.imwrite(p, GOOD_IMG[:200])
    plain, padded = T.load_image(p), T.load_image(p, pad=1.4)
    assert plain.shape[0] == padded.shape[0] == T.HEIGHT
    assert padded.shape[1] < plain.shape[1] * 0.75 and (padded[:20] == 255).all()   # white rows added, content smaller


def test_only_pdmx_rows_get_the_staff_pad():
    assert T.STAFF_PAD == {"pdmx-piano-norm": 1.4}
