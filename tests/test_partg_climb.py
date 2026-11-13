"""Part G rules 5, 6, 7 (eval/partg_climb.py): each threshold pinned just inside and just outside."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import eval.partg_climb as pc  # noqa: E402


def test_constants_are_the_plan_numbers():
    assert (pc.CLIMB_SHARE, pc.MAX_GPU_H_PER_001_NED, pc.MIN_TICKS_BETWEEN_CONFIRM, pc.MAX_FAILED_CANDIDATES, pc.MAX_GPU_H_WITHOUT_WIN, pc.CONFIRM_MIN_GAP_FRACTION) == (1 / 3, 10, 5, 3, 20, 0.5)


def test_rule5_share_and_cost():
    assert pc.climb_budget_ok(climb_spent_h=33.0, remaining_h=100.0)        # a third of 100 (before counting the spend)
    assert not pc.climb_budget_ok(climb_spent_h=34.0, remaining_h=100.0)
    assert pc.win_cost_ok(gpu_h=10.0, gain_ned=0.01)
    assert not pc.win_cost_ok(gpu_h=10.2, gain_ned=0.01)


def test_rule6_confirm_spacing_and_retraction():
    assert pc.confirm_allowed(tuning_win=True, ticks_since_last_confirm=5)
    assert not pc.confirm_allowed(tuning_win=True, ticks_since_last_confirm=4)
    assert not pc.confirm_allowed(tuning_win=False, ticks_since_last_confirm=50)
    assert not pc.confirm_retracts(tuning_gap=0.04, confirm_gap=0.02)      # exactly half keeps the win
    assert pc.confirm_retracts(tuning_gap=0.04, confirm_gap=0.0199)


def test_rule7_ceiling():
    assert not pc.ceiling_reached(consecutive_failed=2, gpu_h_since_last_win=19.9)
    assert pc.ceiling_reached(consecutive_failed=3, gpu_h_since_last_win=0)
    assert pc.ceiling_reached(consecutive_failed=0, gpu_h_since_last_win=20.0)
