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
import os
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


def _require_tuning_tier(pr: dict):
    if pr.get("tier") != "tuning":
        raise RuleViolation(f"prereg tier is {pr.get('tier')!r}; winners are selected on the tuning tier only "
                            "(confirm and the sealed test are for reporting, never for choosing)")


def load_prereg(stage: str, prereg_dir: Path = PROJECT / "train" / "prereg") -> dict:
    p = prereg_dir / f"{stage}.json"
    pr = json.loads(p.read_text())
    _require_tuning_tier(pr)
    if not _committed_before_results(p, stage):
        raise RuleViolation(f"{p} was not committed before the first {stage} result was scored")
    return pr


def _committed_before_results(path: Path, stage: str) -> bool:
    """The rule counts as written before the results only if its LAST commit predates every scored result
    and the file has no uncommitted edits (an edit made after seeing results is a different rule)."""
    status = subprocess.run(["git", "status", "--porcelain", "--", str(path)], cwd=PROJECT,
                            capture_output=True, text=True, check=True).stdout.strip()
    if status:
        raise RuleViolation(f"{path} has uncommitted changes ({status[:2].strip()}); commit the rule first")
    out = subprocess.run(["git", "log", "-1", "--format=%cI", "--", str(path)],
                         cwd=PROJECT, capture_output=True, text=True, check=True).stdout.split()
    if not out:
        return False
    committed = out[0]
    scored = [json.loads(p.read_text())["scored_at"] for p in (DATA / "eval" / "results").glob(f"{stage}.*/*.json")]
    from datetime import datetime
    c = datetime.fromisoformat(committed).timestamp()
    return all(datetime.fromisoformat(s.replace("Z", "+00:00")).timestamp() > c for s in scored)


def budget_audit(pr: dict, runs_dir: Path) -> list[str]:
    """Flag any run whose logged FLOPs exceed its arm's declared budget by more than BUDGET_SLACK,
    and any scored result directory that has no run manifest at all."""
    flags = []
    for arm, spec in pr["arms"].items():
        for m in sorted(runs_dir.glob(f"{pr['stage']}.{arm}.n*/manifest.json")):
            spent = json.loads(m.read_text())["flops"]
            if spent > spec["budget_flops"] * BUDGET_SLACK:
                flags.append(f"{m.parent.name}: {spent:.3g} FLOPs > budget {spec['budget_flops']:.3g}")
        for d in sorted((DATA / "eval" / "results").glob(f"{pr['stage']}.{arm}.n*")):
            if not (runs_dir / d.name / "manifest.json").exists():
                flags.append(f"{d.name}: scored result but no manifest.json in {runs_dir}; spend unknown")
    return flags


def seeded_order(n_items: int, seed: int, step: int) -> int:
    """Index of the item trained on at global `step`: epoch e = step // n_items is a fixed permutation
    drawn from (seed, e), so a run resumed from step k after preemption replays exactly the same data."""
    epoch, pos = divmod(step, n_items)
    return random.Random(seed * 1_000_003 + epoch).sample(range(n_items), n_items)[pos]


def save_checkpoint_atomic(obj_bytes: bytes, path: Path) -> None:
    """Write to a temp file beside `path`, fsync, then rename: a kill leaves the old checkpoint whole."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    with open(tmp, "wb") as f:
        f.write(obj_bytes)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def needs_more_seeds(decision: dict, margin: float = 0.01) -> list[str]:
    """The two closest arms (the runner-up pair `decide` compared) when the gap CI upper bound is not
    clearly below 0 by `margin`; those two must be rerun with n=3 seeds before the choice is trusted."""
    if decision["gap_ci95"][1] < -margin:
        return []
    return sorted(decision["predicted_at_target"], key=decision["predicted_at_target"].get)[:2]


def _points(pr: dict, arm: str) -> list[tuple[int, list[dict]]]:
    pts = []
    for d in (DATA / "eval" / "results").glob(f"{pr['stage']}.{arm}.n*"):
        r = json.loads((d / f"{pr['dev_set']}.{pr['tier']}.json").read_text())
        pts.append((int(d.name.rsplit(".n", 1)[1]), r["pages"]))
    if len(pts) < 3:
        raise RuleViolation(f"arm {arm} has {len(pts)} data sizes; the rule needs >= 3")
    return sorted(pts)


def _one_scoring(pr: dict) -> None:
    """Every compared result must come from the same harness and the same ground truth, as eval/claims.py
    requires (#15); a missing hash counts as different."""
    files = [d / f"{pr['dev_set']}.{pr['tier']}.json" for arm in pr["arms"]
             for d in (DATA / "eval" / "results").glob(f"{pr['stage']}.{arm}.n*")]
    for field in ("harness_hash", "gt_hash"):
        seen = {f.parent.name: json.loads(f.read_text()).get(field) for f in files}
        if None in seen.values() or len(set(seen.values())) > 1:
            raise RuleViolation(f"results differ in {field} (or lack it): {seen}")


def _predict(points: list[tuple[int, float]], target: int) -> float:
    xs = [math.log(n) for n, _ in points]
    ys = [math.log(max(v, 1e-6)) for _, v in points]
    mx, my = sum(xs) / len(xs), sum(ys) / len(ys)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sum((x - mx) ** 2 for x in xs)
    return math.exp(my + slope * (math.log(target) - mx))


def decide(pr: dict, n_boot: int = 1000, seed: int = 0) -> dict:
    _require_tuning_tier(pr)
    rnd = random.Random(seed)
    pts = {arm: _points(pr, arm) for arm in pr["arms"]}
    _one_scoring(pr)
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
