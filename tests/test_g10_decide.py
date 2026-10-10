"""G10 proofs: an arm given 2x budget is flagged; a tie goes to the cheaper arm; a clear gap picks the
better arm; fewer than 3 data sizes is refused; choosing is by the curve, not the best small point."""
import importlib
import json

import pytest


def put(tmp, stage, arm, n, ned, spread=0.0, pages=60):
    eds = [round(100 * (ned + (spread if i % 2 else -spread))) for i in range(pages)]
    r = {"pages": [{"page_id": f"p{i}", "archive": "A", "ed": e, "numsyms": 100} for i, e in enumerate(eds)],
         "scored_at": "2030-01-01T00:00:00Z"}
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
