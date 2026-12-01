"""How often each rule of train/lmx_rewards.py fires (issue #138). CPU only, no scoring code run.

  python ops/lmx_rule_rates.py train [SOURCE]        false alarms: share of TRUE training scores each rule rejects
                                                     (default source olimpic-synthetic-lmx; thresholds are set here, never on tuning)
  python ops/lmx_rule_rates.py preds PRED.jsonl [PER_LINE.jsonl]
                                                     share of a model's answers each rule flags; with PER_LINE (rows page_id, ed,
                                                     numsyms from a scored run) also the pooled OMR-NED of flagged vs. other lines
                                                     and the share of all edits on flagged lines. A description, not a result.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "train"))
from lmx_rewards import RULES, check   # noqa: E402


def train_rates(source: str = "olimpic-synthetic-lmx"):
    rows = [json.loads(l)["lmx"] for l in open(ROOT / "data" / "datasets" / source / "train.jsonl")]
    res = [check(t) for t in rows]
    print(f"{source}: {len(rows)} true scores, {sum(r['has_time'] for r in res)} with a time signature")
    for k in RULES:
        n = sum(bool(r[k]) for r in res)
        print(f"  {k:14s} fires on {n:5d} = {n / len(rows):.3f} of correct lines")


def pred_rates(pred_path: str, per_line: str | None = None):
    preds = {r["page_id"]: r["lmx"] for r in map(json.loads, open(pred_path))}
    res = {p: check(t) for p, t in preds.items()}
    lines = {r["page_id"]: r for r in map(json.loads, open(per_line))} if per_line else {}
    tot = sum(r["ed"] for r in lines.values())

    def ned(ids):
        return sum(lines[i]["ed"] for i in ids) / max(1, sum(lines[i]["numsyms"] for i in ids))

    print(f"{pred_path}: {len(preds)} answers (description, not a result)")
    for k in RULES:
        on = [p for p in preds if res[p][k]]
        msg = f"  {k:14s} fires on {len(on):4d}"
        if lines:
            off = [p for p in preds if not res[p][k] and p in lines]
            on = [p for p in on if p in lines]
            msg += f"; OMR-NED there {ned(on):.3f} vs {ned(off):.3f}; share of all edits {sum(lines[p]['ed'] for p in on) / tot:.2f}"
        print(msg)


if __name__ == "__main__":
    if len(sys.argv) < 2 or sys.argv[1] not in ("train", "preds"):
        sys.exit(__doc__)
    train_rates(*sys.argv[2:3]) if sys.argv[1] == "train" else pred_rates(*sys.argv[2:4])
