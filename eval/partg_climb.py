"""Part G rules 5, 6, 7 (docs/PLAN_v2.md): the GPU share of the climb, confirm spacing, the ceiling. Numbers are in docs/CONSTANTS.md."""
CLIMB_SHARE = 1 / 3
MAX_GPU_H_PER_001_NED = 10
MIN_TICKS_BETWEEN_CONFIRM = 5
MAX_FAILED_CANDIDATES = 3
MAX_GPU_H_WITHOUT_WIN = 20
CONFIRM_MIN_GAP_FRACTION = 0.5


def climb_budget_ok(climb_spent_h, remaining_h):
    """Rule 5: at most one third of the remaining GPU-h goes to the climb."""
    return climb_spent_h <= CLIMB_SHARE * remaining_h


def win_cost_ok(gpu_h, gain_ned):
    """Rule 5: a win costs at most 10 GPU-h per 0.01 OMR-NED."""
    return gain_ned > 0 and gpu_h <= MAX_GPU_H_PER_001_NED * gain_ned / 0.01 + 1e-9


def confirm_allowed(tuning_win, ticks_since_last_confirm):
    """Rule 6: confirmation-dev is looked at only after a tuning win and at least 5 ticks after the last look."""
    return tuning_win and ticks_since_last_confirm >= MIN_TICKS_BETWEEN_CONFIRM


def confirm_retracts(tuning_gap, confirm_gap):
    """Rule 6: a confirm gap under half the tuning gap retracts the win."""
    return confirm_gap < CONFIRM_MIN_GAP_FRACTION * tuning_gap - 1e-12


def ceiling_reached(consecutive_failed, gpu_h_since_last_win):
    """Rule 7: three failed candidates in a row, or 20 GPU-h without a win, ends the climb on that axis."""
    return consecutive_failed >= MAX_FAILED_CANDIDATES or gpu_h_since_last_win >= MAX_GPU_H_WITHOUT_WIN
