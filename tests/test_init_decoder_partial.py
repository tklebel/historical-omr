"""--init-decoder with a larger vocabulary (train/train_smt.py init_decoder): a model whose vocabulary extends the file's (LMX 184 ids -> LMX-plus 205 ids,
the first 184 ids the same tokens) copies the vocabulary rows of the file for those ids and keeps fresh rows for the rest. Needs .venv-gpu and the SMT checkout.
Run: CUDA_VISIBLE_DEVICES= .venv-gpu/bin/python -m pytest tests/test_init_decoder_partial.py"""
import json
import os
import sys
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parent.parent
pytestmark = pytest.mark.skipif(not (ROOT / "data/raw/git/smt/smt_model").exists(), reason="needs the SMT code checkout in data/raw/git/smt")
sys.path.insert(0, str(ROOT / "train"))
# train_smt reads the image height when imported. Height 64 keeps this file fast, but it must stay private to this file: pytest imports
# every test file before running any, so a leftover OMR_SMT_HEIGHT=64 (or this 64-high module left in sys.modules) made later tests build
# 64-high models and feed them 256-high pictures (test_decode_kv, test_grpo, test_input_check failed in the full suite).
# Bind "train" to this repository's train/ (a folder without __init__.py) before train_smt puts the SMT checkout first on sys.path:
# that checkout has a train.py, which would otherwise answer every later "from train.<module> import" (No module named 'fire').
sys.path.insert(0, str(ROOT))
import train  # noqa: E402,F401
_height, _cached = os.environ.get("OMR_SMT_HEIGHT"), sys.modules.pop("train_smt", None)
os.environ["OMR_SMT_HEIGHT"] = "64"
import train_smt as T  # noqa: E402
sys.modules.pop("train_smt")
if _cached is not None:
    sys.modules["train_smt"] = _cached
if _height is None:
    del os.environ["OMR_SMT_HEIGHT"]
else:
    os.environ["OMR_SMT_HEIGHT"] = _height

TINY = dict(d_model=32, dim_ff=64, num_dec_layers=1, attn_heads=2)
LMX = json.load(open(ROOT / "train/vocab_lmx.json"))["w2i"]
PLUS = json.load(open(ROOT / "train/vocab_lmxplus.json"))["w2i"]
VOCAB_KEYS = ("embedding.weight", "vocab_projection.weight", "vocab_projection.bias")


def fake_init_file(tmp_path, w2i):
    torch.manual_seed(1)
    src = T.model_for(w2i, pretrained=False, **TINY)
    path = tmp_path / "textdec.pt"
    torch.save({"model": src.state_dict(), "w2i": w2i, "manifest": {}}, path)
    return src.decoder.state_dict(), path


def test_larger_vocabulary_copies_the_first_rows_and_keeps_the_new_ones_fresh(tmp_path):
    n = len(LMX)
    assert (n, len(PLUS)) == (184, 205)
    src, path = fake_init_file(tmp_path, LMX)
    torch.manual_seed(2)
    model = T.model_for(PLUS, pretrained=False, **TINY)
    fresh = {k: v.clone() for k, v in model.decoder.state_dict().items()}
    rec = T.init_decoder(model, str(path))
    got = model.decoder.state_dict()
    for k in VOCAB_KEYS:
        assert torch.equal(got[k][:n], src[k]), k
        assert torch.equal(got[k][n:], fresh[k][n:]), k
    for k in src:
        if k not in VOCAB_KEYS:
            assert torch.equal(got[k], src[k]), k
    assert (rec["vocab_rows_copied"], rec["vocab_rows_new"]) == (184, 21)


def test_same_vocabulary_still_loads_whole(tmp_path):
    src, path = fake_init_file(tmp_path, LMX)
    model = T.model_for(LMX, pretrained=False, **TINY)
    T.init_decoder(model, str(path))
    assert all(torch.equal(model.decoder.state_dict()[k], v) for k, v in src.items())


def test_shuffled_w2i_in_the_file_is_refused(tmp_path):
    _, path = fake_init_file(tmp_path, LMX)
    ck = torch.load(path, weights_only=False)
    toks = list(LMX)
    toks[10], toks[11] = toks[11], toks[10]
    ck["w2i"] = {t: i for i, t in enumerate(toks)}
    torch.save(ck, path)
    with pytest.raises(SystemExit, match="refusing"):
        T.init_decoder(T.model_for(PLUS, pretrained=False, **TINY), str(path))


def test_smaller_model_vocabulary_is_refused(tmp_path):
    _, path = fake_init_file(tmp_path, PLUS)
    with pytest.raises(SystemExit, match="refusing"):
        T.init_decoder(T.model_for(LMX, pretrained=False, **TINY), str(path))
