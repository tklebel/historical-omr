"""G10 proofs: an arm given 2x budget is flagged; a tie goes to the cheaper arm; a clear gap picks the
better arm; fewer than 3 data sizes is refused; choosing is by the curve, not the best small point."""
import importlib
import json

import pytest


def put(tmp, stage, arm, n, ned, spread=0.0, pages=60, harness="h1", gt="g1"):
    eds = [round(100 * (ned + (spread if i % 2 else -spread))) for i in range(pages)]
    r = {"pages": [{"page_id": f"p{i}", "archive": "A", "ed": e, "numsyms": 100} for i, e in enumerate(eds)],
         "scored_at": "2030-01-01T00:00:00Z", "harness_hash": harness, "gt_hash": gt}
    d = tmp / "eval" / "results" / f"{stage}.{arm}.n{n}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "dev.tuning.json").write_text(json.dumps(r))


@pytest.fixture
def dc(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    import eval.harness as h
    importlib.reload(h)
    import train.decide as d
    d = importlib.reload(d)
    d._tmp = tmp_path
    d._pr = {"stage": "s1", "dev_set": "dev", "tier": "tuning", "target_size": 100000,
             "arms": {"big": {"budget_flops": 1e18, "cost_at_target": 10},
                      "cheap": {"budget_flops": 1e18, "cost_at_target": 1}}}
    return d


def test_double_budget_is_flagged(dc, tmp_path):
    for arm, flops in (("big", 2e18), ("cheap", 1e18)):
        m = tmp_path / "runs" / f"s1.{arm}.n1000"
        m.mkdir(parents=True)
        (m / "manifest.json").write_text(json.dumps({"flops": flops}))
    flags = dc.budget_audit(dc._pr, tmp_path / "runs")
    assert len(flags) == 1 and flags[0].startswith("s1.big")


def test_tie_goes_to_cheaper_arm(dc):
    for n, v in ((1000, 0.5), (3000, 0.4), (10000, 0.32)):
        put(dc._tmp, "s1", "big", n, v - 0.002, spread=0.15)
        put(dc._tmp, "s1", "cheap", n, v, spread=0.15)
    r = dc.decide(dc._pr)
    assert r["winner"] == "cheap" and "tie-break" in r["why"], r


def test_clear_gap_picks_better_arm(dc):
    for n, v in ((1000, 0.5), (3000, 0.4), (10000, 0.32)):
        put(dc._tmp, "s1", "big", n, v - 0.1, spread=0.01)
        put(dc._tmp, "s1", "cheap", n, v, spread=0.01)
    assert dc.decide(dc._pr)["winner"] == "big"


def test_curve_beats_best_small_point(dc):
    # 'cheap' has the best measured point (0.33 vs 0.34) but flattens; 'big' improves faster and is
    # predicted ~0.19 vs ~0.27 at target. Picking the best small point would choose 'cheap'.
    for n, cheap, big in ((1000, 0.40, 0.60), (3000, 0.37, 0.45), (10000, 0.33, 0.34)):
        put(dc._tmp, "s1", "cheap", n, cheap, spread=0.01)
        put(dc._tmp, "s1", "big", n, big, spread=0.01)
    assert dc.decide(dc._pr)["winner"] == "big"


def test_two_sizes_refused(dc):
    for n in (1000, 3000):
        put(dc._tmp, "s1", "big", n, 0.4)
        put(dc._tmp, "s1", "cheap", n, 0.4)
    with pytest.raises(dc.RuleViolation, match=">= 3"):
        dc.decide(dc._pr)


def test_prereg_written_after_results_is_refused(dc, tmp_path, monkeypatch):
    import subprocess
    repo = tmp_path / "repo"
    (repo / "train" / "prereg").mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    (repo / "train" / "prereg" / "s1.json").write_text(json.dumps(dc._pr))
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "p"], cwd=repo, check=True)
    monkeypatch.setattr(dc, "PROJECT", repo)
    put(dc._tmp, "s1", "big", 1000, 0.4)  # scored_at 2030: after the commit
    assert dc.load_prereg("s1", repo / "train" / "prereg")["stage"] == "s1"
    late = dc._tmp / "eval" / "results" / "s1.cheap.n1000"
    late.mkdir(parents=True)
    (late / "dev.tuning.json").write_text(json.dumps({"pages": [], "scored_at": "2001-01-01T00:00:00Z"}))
    with pytest.raises(dc.RuleViolation, match="not committed before"):
        dc.load_prereg("s1", repo / "train" / "prereg")


def _repo_with_prereg(dc, tmp_path, date):
    import subprocess
    repo = tmp_path / "repo"
    (repo / "train" / "prereg").mkdir(parents=True)
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    (repo / "train" / "prereg" / "s1.json").write_text(json.dumps(dc._pr))
    commit(repo, date)
    return repo


def commit(repo, date):
    import os
    import subprocess
    env = dict(os.environ, GIT_COMMITTER_DATE=date, GIT_AUTHOR_DATE=date)
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "p"],
                   cwd=repo, check=True, env=env)


def _scored(dc, when):
    d = dc._tmp / "eval" / "results" / "s1.big.n1000"
    d.mkdir(parents=True)
    (d / "dev.tuning.json").write_text(json.dumps({"pages": [], "scored_at": when}))


def test_uncommitted_rule_edit_is_refused(dc, tmp_path, monkeypatch):
    repo = _repo_with_prereg(dc, tmp_path, "2025-01-01T00:00:00Z")
    monkeypatch.setattr(dc, "PROJECT", repo)
    _scored(dc, "2026-01-01T00:00:00Z")
    pre = repo / "train" / "prereg"
    assert dc.load_prereg("s1", pre)["stage"] == "s1"
    edited = dict(dc._pr, rule="changed after seeing results")
    (pre / "s1.json").write_text(json.dumps(edited))
    with pytest.raises(dc.RuleViolation, match="uncommitted"):
        dc.load_prereg("s1", pre)


def test_rule_edit_committed_after_scoring_is_refused(dc, tmp_path, monkeypatch):
    repo = _repo_with_prereg(dc, tmp_path, "2025-01-01T00:00:00Z")
    monkeypatch.setattr(dc, "PROJECT", repo)
    _scored(dc, "2026-01-01T00:00:00Z")
    pre = repo / "train" / "prereg"
    assert dc.load_prereg("s1", pre)["stage"] == "s1"
    (pre / "s1.json").write_text(json.dumps(dict(dc._pr, rule="changed after seeing results")))
    commit(repo, "2026-06-01T00:00:00Z")
    with pytest.raises(dc.RuleViolation, match="not committed before"):
        dc.load_prereg("s1", pre)


def _manifest(tmp_path, arm, n, flops):
    m = tmp_path / "runs" / f"s1.{arm}.n{n}"
    m.mkdir(parents=True)
    (m / "manifest.json").write_text(json.dumps({"flops": flops}))


def test_result_without_manifest_is_flagged(dc, tmp_path):
    _manifest(tmp_path, "big", 1000, 1e18)
    put(dc._tmp, "s1", "big", 1000, 0.4)
    put(dc._tmp, "s1", "cheap", 1000, 0.4)  # results exist, no run manifest
    flags = dc.budget_audit(dc._pr, tmp_path / "runs")
    assert len(flags) == 1 and "s1.cheap.n1000" in flags[0] and "no manifest" in flags[0]


def test_one_and_a_half_times_budget_is_flagged_and_five_percent_is_not(dc, tmp_path):
    _manifest(tmp_path, "big", 1000, 1.5e18)
    _manifest(tmp_path, "cheap", 1000, 1.05e18)
    flags = dc.budget_audit(dc._pr, tmp_path / "runs")
    assert len(flags) == 1 and flags[0].startswith("s1.big")


def test_seeded_order_is_deterministic_and_a_permutation_per_epoch(dc):
    n = 50
    a = [dc.seeded_order(n, 7, s) for s in range(2 * n)]
    assert a == [dc.seeded_order(n, 7, s) for s in range(2 * n)]  # replay after a resume at any step
    assert sorted(a[:n]) == list(range(n)) and sorted(a[n:]) == list(range(n))
    assert a[:n] != a[n:]  # epochs differ
    assert a != [dc.seeded_order(n, 8, s) for s in range(2 * n)]  # seeds differ


def test_checkpoint_write_is_atomic(dc, tmp_path, monkeypatch):
    p = tmp_path / "ck" / "model.bin"
    dc.save_checkpoint_atomic(b"old", p)
    assert p.read_bytes() == b"old"

    def boom(*a):
        raise OSError("preempted")
    monkeypatch.setattr(dc.os, "replace", boom)
    with pytest.raises(OSError):
        dc.save_checkpoint_atomic(b"new-and-longer", p)
    assert p.read_bytes() == b"old"  # a kill between write and rename cannot damage the old file


def test_needs_more_seeds_returns_two_closest_arms_when_ci_is_near_zero(dc):
    base = {"predicted_at_target": {"a": 0.30, "b": 0.31, "c": 0.5}}
    assert dc.needs_more_seeds(dict(base, gap_ci95=[-0.05, 0.02])) == ["a", "b"]  # straddles 0
    assert dc.needs_more_seeds(dict(base, gap_ci95=[-0.05, -0.005]), margin=0.01) == ["a", "b"]  # within margin
    assert dc.needs_more_seeds(dict(base, gap_ci95=[-0.05, -0.03]), margin=0.01) == []  # clear gap


@pytest.mark.parametrize("tier", ["test", "confirm", None])
def test_prereg_selecting_on_sealed_or_confirm_tier_is_refused(dc, tmp_path, monkeypatch, tier):
    pr = {k: v for k, v in dc._pr.items() if k != "tier"}
    if tier:
        pr["tier"] = tier
    dc._pr = pr
    repo = _repo_with_prereg(dc, tmp_path, "2025-01-01T00:00:00Z")  # committed long before any result
    monkeypatch.setattr(dc, "PROJECT", repo)
    with pytest.raises(dc.RuleViolation, match="tuning"):
        dc.load_prereg("s1", repo / "train" / "prereg")


def test_decide_itself_refuses_a_non_tuning_tier(dc):
    for n, v in ((1000, 0.5), (3000, 0.4), (10000, 0.32)):
        put(dc._tmp, "s1", "big", n, v)
        put(dc._tmp, "s1", "cheap", n, v)
    with pytest.raises(dc.RuleViolation, match="tuning"):
        dc.decide(dict(dc._pr, tier="test"))


def test_three_arms_compared_against_the_runner_up_not_the_worst(dc):
    dc._pr["arms"]["awful"] = {"budget_flops": 1e18, "cost_at_target": 0.1}
    for n, v in ((1000, 0.5), (3000, 0.4), (10000, 0.32)):
        put(dc._tmp, "s1", "big", n, v - 0.002, spread=0.15)   # best by a hair
        put(dc._tmp, "s1", "cheap", n, v, spread=0.15)         # runner-up, statistically tied with 'big'
        put(dc._tmp, "s1", "awful", n, v + 0.3, spread=0.01)   # far worse and cheapest
    r = dc.decide(dc._pr)
    assert r["winner"] == "cheap" and "tie-break" in r["why"], r
    assert r["gap_ci95"][0] < 0 < r["gap_ci95"][1], r["gap_ci95"]


def test_selection_reads_only_the_dev_set_file_it_names_never_confirm_or_test(dc):  # N38
    for n, v in ((1000, 0.5), (3000, 0.4), (10000, 0.32)):
        put(dc._tmp, "s1", "big", n, v - 0.1, spread=0.01)
        put(dc._tmp, "s1", "cheap", n, v, spread=0.01)
    before = dc.decide(dc._pr)
    assert before["winner"] == "big"
    for n in (1000, 3000, 10000):  # sealed-tier results sitting beside the dev file, sorting after it, saying the opposite
        for arm, ned in (("big", 0.9), ("cheap", 0.1)):
            d = dc._tmp / "eval" / "results" / f"s1.{arm}.n{n}"
            for name in ("zz.confirm.json", "zz.test.json", "dev.test.json"):
                page = {"page_id": "p0", "archive": "A", "ed": round(100 * ned), "numsyms": 100}
                (d / name).write_text(json.dumps({"pages": [page] * 60, "scored_at": "2030-01-01T00:00:00Z"}))
    assert dc.decide(dc._pr) == before


def test_gap_interval_is_the_95_percent_one_not_a_narrower_one(dc):  # R49
    # 'big' is ahead by 0.06 on noisy pages: the 95% interval of the gap still reaches above 0 (so tie-break
    # to the cheaper arm), while a 50% interval would sit entirely below 0 and wrongly crown 'big'.
    for n, v in ((1000, 0.5), (3000, 0.4), (10000, 0.32)):
        put(dc._tmp, "s1", "big", n, v - 0.06, spread=0.15)
        put(dc._tmp, "s1", "cheap", n, v, spread=0.15)
    r = dc.decide(dc._pr)
    assert r["gap_ci95"][1] > 0 and r["winner"] == "cheap", r
    assert r["gap_ci95"][0] < -0.10  # 2.5th percentile: a 25-75% interval would give about -0.05


def _three_sizes(dc, **odd):
    for n, v in ((1000, 0.5), (3000, 0.4), (10000, 0.32)):
        put(dc._tmp, "s1", "big", n, v - 0.1, spread=0.01, **(odd if n == 3000 else {}))
        put(dc._tmp, "s1", "cheap", n, v, spread=0.01)


@pytest.mark.parametrize("odd", [{"harness": "h2"}, {"gt": "g2"}, {"harness": None}, {"gt": None}])
def test_results_scored_by_another_harness_or_ground_truth_are_refused(dc, odd):
    """Issue #15: arms are compared only if every result carries the same harness_hash and gt_hash."""
    _three_sizes(dc, **odd)
    with pytest.raises(dc.RuleViolation, match="harness_hash|gt_hash"):
        dc.decide(dc._pr)
