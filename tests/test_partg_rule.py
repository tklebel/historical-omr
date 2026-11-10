"""Part G win rule (eval/partg_verdict.py). Every threshold is pinned just inside and just outside; each clause blocks a win on its own;
the harness-hash, line-id, hardware and seed-count refusals are tested. Synthetic results: 80 lines, 40 songs, one song per two lines."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.harness import HarnessRefused  # noqa: E402
from eval.partg_verdict import verdict  # noqa: E402

H = dict(harness_hash="h", eval_set="e", tier="t", gt_hash="g")


def res(ned, ratio=1.0, failed=0, hit=0, ids="p", h="h", noise=0.0):
    """ned = OMR-NED of the result (ed = ned * numsyms per line); ratio = predicted/GT symbols (gt 1000 per line, numsyms = both scores).
    noise > 0 alternates the per-song ed up and down by noise so the song-level CI has width."""
    gt, pred = 1000, round(1000 * ratio)
    pages = [{"page_id": f"{ids}{s}_{k}", "song": f"s{s}", "ed": (ned + (noise if s % 2 else -noise)) * (gt + pred), "numsyms": gt + pred, "gt_numsyms": gt}
             for s in range(40) for k in range(2)]
    return {**H, "harness_hash": h, "model": "m", "pages": pages, "omr_ned": ned, "n_failed_lines": failed, "n_replaced_by_placeholder": 0, "hit_max_len": hit}


def three(**kw):
    return [res(**kw) for _ in range(3)]


def v(cand_kw, inc_kw=None, **kw):
    return verdict(three(**cand_kw), three(**(inc_kw or dict(ned=0.30))), **kw)


def test_clear_win():
    r = v(dict(ned=0.20))
    assert r["win"] is True and r["failed_clauses"] == []


@pytest.mark.parametrize("cand,win", [(0.2799, True), (0.2800, True), (0.2801, False)])   # gap 0.0201 / 0.0200 (inclusive) / 0.0199
def test_gap_threshold(cand, win):
    assert v(dict(ned=cand))["win"] is win


@pytest.mark.parametrize("cand,win", [(0.2699, True), (0.2700, True), (0.2701, False)])   # after more than 30 candidates the gap needed is 0.03
def test_gap_threshold_after_30_candidates(cand, win):
    assert v(dict(ned=cand), k_tested=31)["win"] is win
    assert v(dict(ned=0.2750), k_tested=30)["win"] is True      # exactly 30 candidates still needs only 0.02


def test_best_of_k_gain_blocks():
    inc = [res(ned=0.30 + d) for d in (-0.05, 0.0, 0.05)]       # seed sd 0.05: gain at k=20 is 0.05*sqrt(2 ln 20) = 0.1224
    cand = three(ned=0.20)
    assert verdict(cand, inc, k_tested=20)["failed_clauses"] == ["best_of_k"]
    assert verdict(cand, inc, k_tested=2)["win"] is True        # gain 0.0589 < gap 0.10


@pytest.mark.parametrize("ratio,win", [(0.970, True), (0.969, False), (1.030, True), (1.031, False)])
def test_symbol_ratio_band(ratio, win):
    r = v(dict(ned=0.20, ratio=ratio))
    assert r["win"] is win and (win or r["failed_clauses"] == ["symbol_ratio"])


@pytest.mark.parametrize("failed,win", [(1 + 5, True), (1 + 6, False)])        # incumbent has 1 failure per seed run: 3 in all; limit is 3 + 5 over the three seeds
def test_failed_conversion_slack(failed, win):
    cand = [res(ned=0.20, failed=0), res(ned=0.20, failed=0), res(ned=0.20, failed=failed - 1)]
    inc = [res(ned=0.30, failed=0), res(ned=0.30, failed=0), res(ned=0.30, failed=0)]
    r = verdict(cand, inc)
    assert (r["failed"][0] == failed - 1) and r["win"] is (failed - 1 <= 5)


@pytest.mark.parametrize("hit,win", [(5, True), (6, False)])
def test_hit_max_len_slack(hit, win):
    r = verdict([res(ned=0.20, hit=hit), res(ned=0.20), res(ned=0.20)], three(ned=0.30))
    assert r["win"] is win and (win or r["failed_clauses"] == ["hit_max_len"])


def test_ci_including_zero_blocks():
    r = verdict(three(ned=0.28, noise=0.12), three(ned=0.30))       # mean gap 0.02, per-song swings of 0.12 widen the CI past 0
    assert r["win"] is False and r["failed_clauses"] == ["ci"]


def test_refusals():
    with pytest.raises(ValueError):                                  # 2 seeds
        verdict(three(ned=0.2)[:2], three(ned=0.3))
    with pytest.raises(ValueError):                                  # seeds with different hashes
        verdict([res(ned=0.2), res(ned=0.2), res(ned=0.2, h="x")], three(ned=0.3))
    with pytest.raises(HarnessRefused):                              # candidate and incumbent under different hashes
        verdict(three(ned=0.2, h="x"), three(ned=0.3))
    with pytest.raises(ValueError):                                  # seeds with different line ids
        verdict([res(ned=0.2), res(ned=0.2), res(ned=0.2, ids="q")], three(ned=0.3))
    with pytest.raises(ValueError):                                  # different hardware class
        verdict(three(ned=0.2), three(ned=0.3), hardware=("H100", "L40S"))
    bad = three(ned=0.2)
    del bad[0]["hit_max_len"]
    with pytest.raises(KeyError):                                    # a missing count is never defaulted
        verdict(bad, three(ned=0.3))
