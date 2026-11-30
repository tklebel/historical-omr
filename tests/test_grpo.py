"""Issue #138: the sampling decoder (train/sample_decode.py), the beam candidates for the reranking control
(train/beam_decode.beam_candidates) and the GRPO pieces (train/grpo_smt.py). CPU only, with the tiny model of test_decode_kv."""
import sys
from pathlib import Path

import pytest
import torch

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT), str(ROOT / "train"), str(ROOT / "tests")]
import train  # noqa: E402,F401  (this repo's train/ before any import puts the SMT checkout, which has a train.py, first on sys.path)


# ---- sampling decoder and GRPO pieces ----------------------------------------------------------------------------------

def test_sampling_at_temperature_zero_is_greedy():
    from fast_decode import greedy
    from sample_decode import sample
    from test_decode_kv import MAX_LEN, encoder_out, tiny_model
    model, w2i = tiny_model()
    enc = encoder_out(model)
    g_seq, g_fin = greedy(model, enc, w2i, MAX_LEN)
    s_seq, s_fin, _ = sample(model, enc, w2i, MAX_LEN, temperature=0)
    assert s_seq.tolist() == g_seq.tolist() and s_fin.tolist() == g_fin.tolist()


def test_sampled_logp_matches_the_teacher_forced_pass_and_seed_repeats():
    from grpo_smt import answer_mask, token_logprobs
    from sample_decode import sample
    from test_decode_kv import MAX_LEN, encoder_out, tiny_model
    model, w2i = tiny_model()
    enc = encoder_out(model, batch=3).repeat_interleave(4, 0)
    seq, fin, logp = sample(model, enc, w2i, MAX_LEN, generator=torch.Generator().manual_seed(1))
    seq2, _, _ = sample(model, enc, w2i, MAX_LEN, generator=torch.Generator().manual_seed(1))
    assert seq.tolist() == seq2.tolist()
    assert len({tuple(s) for s in seq.tolist()}) > 3   # samples differ
    with torch.no_grad():
        full = (token_logprobs(model, enc, seq) * answer_mask(seq, w2i["<eos>"])).sum(1)
    assert torch.allclose(full, logp, atol=1e-3), (full, logp)


def test_group_advantages_and_answer_mask():
    from grpo_smt import answer_mask, group_advantages
    adv = group_advantages(torch.tensor([1.0, 1.0, 1.0, 0.0, 1.0, 2.0]), 3)
    assert adv[:3].tolist() == [0.0, 0.0, 0.0]   # one reward for the whole group: no signal
    assert abs(float(adv[3:].sum())) < 1e-5 and adv[5] > 0 > adv[3]
    seq = torch.tensor([[1, 5, 2, 0, 0], [1, 5, 6, 7, 8]])   # <bos>=1, <eos>=2, <pad>=0
    assert answer_mask(seq, 2).tolist() == [[1, 1, 0, 0], [1, 1, 1, 1]]


def test_one_grpo_step_raises_the_better_answer():
    from grpo_smt import answer_mask, grpo_loss, token_logprobs
    from sample_decode import sample
    from test_decode_kv import MAX_LEN, encoder_out, tiny_model
    import copy
    model, w2i = tiny_model()
    ref = copy.deepcopy(model).requires_grad_(False)
    enc = encoder_out(model, batch=1).repeat_interleave(2, 0)
    seq, _, _ = sample(model, enc, w2i, MAX_LEN, generator=torch.Generator().manual_seed(3))
    assert seq[0].tolist() != seq[1].tolist()
    mask = answer_mask(seq, w2i["<eos>"])
    before = (token_logprobs(model, enc, seq).detach() * mask).sum(1)
    opt = torch.optim.SGD(model.parameters(), lr=1e-6)   # the random tiny model has gradient norm ~160
    loss, _, kl, logp_update = grpo_loss(model, ref, enc, enc, seq, torch.tensor([1.0, -1.0]), w2i["<eos>"], beta=0.02)
    assert torch.allclose(logp_update, before, atol=1e-4)   # the update's per-answer log-probability, logged against the sampler's
    assert float(kl) == pytest.approx(0.0, abs=1e-6)   # same weights as the reference before the step
    loss.backward()
    opt.step()
    after = (token_logprobs(model, enc, seq).detach() * mask).sum(1)
    assert after[0] > before[0] and after[1] < before[1]


def test_beam_candidates_first_row_is_the_beam_answer():
    from train.beam_decode import beam_candidates, beam_decode
    from test_decode_kv import MAX_LEN, encoder_out, tiny_model
    model, w2i = tiny_model()
    enc = encoder_out(model, batch=3)
    seq, fin, score = beam_decode(model, enc, w2i, MAX_LEN, beam=4, return_scores=True)
    cands = beam_candidates(model, enc, w2i, MAX_LEN, beam=4)
    for i, (cseq, cfin, cscore) in enumerate(cands):
        assert cseq.shape[0] == 4 and (cscore[:-1] >= cscore[1:]).all()   # best first
        n = cseq.shape[1]
        assert cseq[0].tolist() == seq[i, :n].tolist() and bool(cfin[0]) == bool(fin[i])
        assert float(cscore[0]) == pytest.approx(float(score[i]), abs=1e-4)


def test_model_is_rebuilt_from_the_manifest():
    """Stock runs pass nothing (main's model_for works); MuSViT and wider runs pass what predict_smt.run_encoder/run_dims read."""
    from grpo_smt import model_kwargs
    assert model_kwargs({"target": "lmx"}) == {}
    assert model_kwargs({"encoder": "convnext", "d_model": 256, "dim_ff": 256}) == {}
    assert model_kwargs({"encoder": "musvit"}) == {"encoder": "musvit", "pretrained": False}
    assert model_kwargs({"encoder": "musvit", "d_model": 512}) == {"encoder": "musvit", "pretrained": False, "d_model": 512, "dim_ff": 256}



def test_drift_stop_watches_held_out_counts_against_the_start():
    from grpo_smt import drift
    start = {"heldout_n_notes": 400, "heldout_n_rests": 60, "heldout_n_ties": 10}
    assert drift(start, {"heldout_n_notes": 390, "heldout_n_rests": 58, "heldout_n_ties": 2}) == []   # 2.5%, 3.3%; ties too few to judge
    assert drift(start, {"heldout_n_notes": 370, "heldout_n_rests": 66, "heldout_n_ties": 10}) == [("notes", 400, 370), ("rests", 60, 66)]


def test_summary_compares_every_count_and_the_staves_with_the_truth():
    from grpo_smt import summary
    from lmx_rewards import reward
    truth = "measure key:fifths:0 clef:G2 staff:1 clef:F4 staff:2 C4 voice:1 whole staff:1 backup whole C3 voice:5 whole staff:2"
    no_left = "measure key:fifths:0 clef:G2 staff:1 C4 voice:1 whole staff:1"
    infos = [reward(a, truth)[1] for a in (truth, no_left)]
    row = summary(infos, [truth, truth])
    assert row["staffs_mismatch"] == 0.5 and row["notes_ratio"] == 0.75 and row["n_notes"] == 3
    assert row["ties_ratio"] is None   # the truth has no ties: no ratio rather than a misleading 0


def test_arm_a_plan_matches_the_grpo_hours():
    from grpo_arm_a import plan
    start = {"step": 256000, "gpu_hours": 8.0}   # 32,000 supervised steps per GPU-hour
    p = plan(start, 256000, [2.5, 2.0])
    assert p["matched_gpu_hours"] == 2.5 and p["arm_a_steps"] == 256000 + 80000
    assert plan(start, 256000, [2.5], keep_every=32000)["kept_checkpoint"] == "step_320000.pt"   # 336,000 -> nearest kept 320,000
