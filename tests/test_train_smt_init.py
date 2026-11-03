"""--init in train/train_smt_init.py (stage 2 rows A4, A5). Needs .venv-gpu. Run: .venv-gpu/bin/python -m pytest tests/test_train_smt_init.py
Set INIT_MODULE=train_smt to see the tests fail against the file that has no --init."""
import json
import os
import sys
from pathlib import Path

import pytest
import torch
from safetensors.torch import save_file

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import train.kern_target  # noqa: E402,F401  (pins the `train` package before train_smt puts smt's own train.py first)
sys.path.insert(0, str(ROOT / "train"))
T = __import__(os.environ.get("INIT_MODULE", "train_smt_init"))

OURS = {t: i for i, t in enumerate(T.SPECIAL + ["a", "b", "c", "new1", "new2"])}   # a b c shared, new1 new2 not in the released model
RELEASED = {"x_dropped": 0, "c": 1, "<pad>": 2, "a": 3, "b": 4}                      # different order on purpose


def released_dir(tmp_path):
    ref = T.model_for({**{k: v for k, v in zip(RELEASED, range(len(RELEASED)))}})   # same architecture, 5 tokens
    sd = {k: v.clone() for k, v in ref.state_dict().items()}
    (tmp_path / "config.json").write_text(json.dumps({"model_type": "SMT", "w2i": RELEASED}))
    save_file(sd, tmp_path / "model.safetensors")
    return sd


def test_shared_token_rows_follow_the_token_not_the_index(tmp_path):
    sd = released_dir(tmp_path)
    model, info = T.load_init(str(tmp_path), OURS)
    emb, proj, bias = (model.state_dict()[k] for k in ("decoder.embedding.weight", "decoder.vocab_projection.weight", "decoder.vocab_projection.bias"))
    for tok in ("a", "b", "c", "<pad>"):
        assert torch.equal(emb[OURS[tok]], sd["decoder.embedding.weight"][RELEASED[tok]])
        assert torch.equal(proj[OURS[tok]], sd["decoder.vocab_projection.weight"][RELEASED[tok]])
        assert bias[OURS[tok]] == sd["decoder.vocab_projection.bias"][RELEASED[tok]]
    assert not any(torch.equal(emb[OURS[t]], sd["decoder.embedding.weight"][i]) for t in ("new1", "new2") for i in range(5))
    assert (info["tokens_remapped"], info["tokens_new_random_init"], info["tokens_released_dropped"]) == (4, len(OURS) - 4, 1)
    k = "decoder.decoder.layers.0.self_attn.out_proj.weight"
    assert torch.equal(model.state_dict()[k], sd[k])   # everything else loads unchanged


def test_wrong_architecture_is_refused(tmp_path):
    released_dir(tmp_path)
    (tmp_path / "config.json").write_text(json.dumps({"model_type": "other", "w2i": RELEASED}))
    with pytest.raises(SystemExit):
        T.load_init(str(tmp_path), OURS)


def test_kern_text_for_transcoda():
    assert T.kern_text("**ekern_1.0\t**ekern_1.0\n4·B·-\t4·d 4·g\n") == "**kern\t**kern\n4B-\t4d 4g\n"
