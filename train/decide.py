"""G10: controlled comparisons with a decision rule written before the results exist.

A stage's prereg file (train/prereg/<stage>.json, committed before any of its runs are scored):
  {"stage", "metric": "omr_ned", "dev_set", "tier": "tuning", "target_size",
   "arms": {name: {"diff": "...", "budget_flops": F, "cost_at_target": C}},
   "rule": "lowest predicted NED at target_size; winner only if the 95% CI of its gap to the runner-up
            excludes 0, else the arm with the lower cost_at_target"}

Each arm has results at >= 3 data sizes: data/eval/results/<stage>.<arm>.n<size>/<dev_set>.<tier>.json,
and logs its spent FLOPs in train/runs/<stage>.<arm>.n<size>/manifest.json ("flops").
Arms are compared by the value a log-log fit predicts at target_size (by slope, not by the best small point),
with page-bootstrap CIs.
"""
import json
import math
import random
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.harness import DATA, _ned  # noqa: E402

PROJECT = Path(__file__).resolve().parent.parent
BUDGET_SLACK = 1.10


class RuleViolation(Exception):
    pass


def load_prereg(stage: str, prereg_dir: Path = PROJECT / "train" / "prereg") -> dict:
    p = prereg_dir / f"{stage}.json"
    pr = json.loads(p.read_text())
    if not _committed_before_results(p, stage):
        raise RuleViolation(f"{p} was not committed before the first {stage} result was scored")
    return pr


def _committed_before_results(path: Path, stage: str) -> bool:
    out = subprocess.run(["git", "log", "--diff-filter=A", "--format=%cI", "--", str(path)],
                         cwd=PROJECT, capture_output=True, text=True).stdout.split()
    if not out:
        return False
    committed = out[-1]
    scored = [json.loads(p.read_text())["scored_at"] for p in (DATA / "eval" / "results").glob(f"{stage}.*/*.json")]
    from datetime import datetime
    c = datetime.fromisoformat(committed).timestamp()
    return all(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() > c for s in scored)


def budget_audit(pr: dict, runs_dir: Path) -> list[str]:
    """Flag any run whose logged FLOPs exceed its arm's declared budget by more than BUDGET_SLACK."""
    flags = []
    for arm, spec in pr["arms"].items():
        for m in sorted(runs_dir.glob(f"{pr['stage']}.{arm}.n*/manifest.json")):
            spent = json.loads(m.read_text())["flops"]
            if spent > spec["budget_flops"] * BUDGET_SLACK:
                flags.append(f"{m.parent.name}: {spent:.3g} FLOPs > budget {spec['budget_flops']:.3g}")
    return flags


def _points(pr: dict, arm: str) -> list[tuple[int, list[dict]]]:
    pts = []
    for d in (DATA / "eval" / "results").glob(f"{pr['stage']}.{arm}.n*"):
        r = json.loads((d / f"{pr['dev_set']}.{pr['tier']}.json").read_text())
        pts.append((int(d.name.rsplit(".n", 1)[1]), r["pages"]))
    if len(pts) < 3:
        raise RuleViolation(f"arm {arm} has {len(pts)} data sizes; the rule needs >= 3")
    return sorted(pts)


def _predict(points: list[tuple[int, float]], target: int) -> float:
    xs = [math.log(n) for n, _ in points]
    ys = [math.log(max(v, 1e-6)) for _, v in points]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return math.exp(my + slope * (math.log(target) - mx))


def decide(pr: dict, n_boot: int = 1000, seed: int = 0) -> dict:
    rnd = random.Random(seed)
    pts = {arm: _points(pr, arm) for arm in pr["arms"]}
    point = {arm: _predict([(n, _ned(pages)) for n, pages in p], pr["target_size"]) for arm, p in pts.items()}
    ranked = sorted(point, key=point.get)
    best, second = ranked[0], ranked[1]
    gaps = []
    for _ in range(n_boot):
        pred = {}
        for arm in (best, second):
            resampled = [(n, _ned([pages[rnd.randrange(len(pages))] for _ in pages])) for n, pages in pts[arm]]
            pred[arm] = _predict(resampled, pr["target_size"])
        gaps.append(pred[best] - pred[second])
    gaps.sort()
    ci = [gaps[int(0.025 * n_boot)], gaps[int(0.975 * n_boot)]]
    if ci[1] < 0:
        winner, why = best, "CI of the gap to the runner-up excludes 0"
    else:
        winner = min((best, second), key=lambda a: pr["arms"][a]["cost_at_target"])
        why = "CI includes 0 -> tie-break: cheaper arm at target"
    return {"winner": winner, "why": why, "predicted_at_target": point, "gap_ci95": ci}
