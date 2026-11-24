import sys
from pathlib import Path
import pytest
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import eval.partg_verdict as pv

OK = dict(climb_spent_h=10.0, remaining_h=100.0, gpu_h=5.0, gain_ned=0.05, consecutive_failed=0, gpu_h_since_last_win=0.0)


def test_no_climb_key_means_no_check():
    assert pv.apply_climb_rules(None, {"win": True}) is None


def test_within_rules_passes_and_ceiling_flag():
    assert pv.apply_climb_rules(OK, {"win": True})["ceiling_reached"] is False
    assert pv.apply_climb_rules({**OK, "consecutive_failed": 3}, {"win": True})["ceiling_reached"] is True


def test_rule5_share_and_cost_refuse():
    with pytest.raises(ValueError, match="rule 5"):
        pv.apply_climb_rules({**OK, "climb_spent_h": 34.0}, {"win": True})
    with pytest.raises(ValueError, match="rule 5"):
        pv.apply_climb_rules({**OK, "gpu_h": 6.0, "gain_ned": 0.005}, {"win": True})


def test_rule6_confirm_needs_win_and_five_ticks():
    with pytest.raises(ValueError, match="rule 6"):
        pv.apply_climb_rules({**OK, "confirm_look": True, "ticks_since_last_confirm": 4}, {"win": True})
    with pytest.raises(ValueError, match="rule 6"):
        pv.apply_climb_rules({**OK, "confirm_look": True, "ticks_since_last_confirm": 9}, {"win": False})
    assert pv.apply_climb_rules({**OK, "confirm_look": True, "ticks_since_last_confirm": 5}, {"win": True})
