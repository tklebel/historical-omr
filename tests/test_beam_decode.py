"""Beam decoding (train/beam_decode.py): beam 1 = greedy, beam 4 never scores below beam 1, env unset = old greedy path and file name."""
import sys
from pathlib import Path

import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train"), str(ROOT / "tests")]
from test_decode_kv import MAX_LEN, encoder_out, tiny_model   # noqa: E402


def test_beam1_equals_greedy():
    from train.beam_decode import beam_decode
    from train.fast_decode import greedy
    model, w2i = tiny_model()
    enc = encoder_out(model)
    g_seq, g_fin = greedy(model, enc, w2i, MAX_LEN)
    b_seq, b_fin = beam_decode(model, enc, w2i, MAX_LEN, beam=1)
    assert b_seq.tolist() == g_seq.tolist()
    assert b_fin.tolist() == g_fin.tolist()


def test_beam4_not_worse_than_beam1():
    from train.beam_decode import beam_decode
    model, w2i = tiny_model()
    enc = encoder_out(model)
    _, _, s1 = beam_decode(model, enc, w2i, MAX_LEN, beam=1, return_scores=True)
    _, _, s4 = beam_decode(model, enc, w2i, MAX_LEN, beam=4, return_scores=True)
    assert (s4 >= s1 - 1e-4).all(), (s1, s4)
    assert (s4 > s1 + 1e-4).any(), "beam 4 should find a better sequence for at least one row"


def test_scores_are_true_logprobs():
    """The score returned must equal the log-probability of the returned tokens under the full-prefix model."""
    from train.beam_decode import beam_decode
    model, w2i = tiny_model()
    enc = encoder_out(model, batch=3)
    seq, _, sc = beam_decode(model, enc, w2i, MAX_LEN, beam=4, return_scores=True)
    with torch.no_grad():
        for i in range(3):
            s = seq[i:i + 1]
            n = s[0].tolist().index(w2i["<eos>"]) + 1 if w2i["<eos>"] in s[0].tolist() else s.shape[1]   # bos + tokens up to and including eos (the random model may emit <pad> mid-line)
            lp = model.forward_decoder(enc[i:i + 1], s[:, :n - 1]).logits.float().log_softmax(-1)
            tot = lp[0].gather(1, s[0, 1:n, None]).sum().item()
            assert abs(tot - sc[i].item()) < 1e-3, (tot, sc[i].item())


def test_repetition_guard_blocks_third_8gram():
    from train.beam_decode import blocked_tokens
    seq = [1, 2, 3, 4, 5, 6, 7, 8] * 2 + [1, 2, 3, 4, 5, 6, 7]   # 8-gram (1..8) already twice; 7 tokens of a third copy
    assert blocked_tokens(seq, n=8, max_repeats=2) == {8}
    assert blocked_tokens(seq[:-8], n=8, max_repeats=2) == set()   # only once so far: allowed


def test_env_unset_is_greedy_and_same_name(monkeypatch):
    from train import predict_smt
    from train.fast_decode import greedy
    monkeypatch.delenv("OMR_DECODE_BEAM", raising=False)
    fn, suffix = predict_smt.decoder_and_suffix()
    assert fn is greedy and suffix == ""
    monkeypatch.setenv("OMR_DECODE_BEAM", "4")
    fn, suffix = predict_smt.decoder_and_suffix()
    assert fn is not greedy and suffix == ".beam4"
