"""Record that our rerun of a competitor reproduced (or not) its published number ON THE COMPETITOR'S OWN SCORER.

Used for competitors whose published number came from a different scorer than ours (eval/claims.py kind "rescored"):
the rerun's outputs are then scored by our harness, and this verdict is what shows the rerun is faithful. Same rule
as the harness's reproduction gate: reproduced iff |ours - published| <= tolerance. Appends to data/eval/baselines.jsonl.

usage: python eval/own_scorer_verdict.py <model> <eval_set> <ours> <published> <tolerance> <source>   (NEDs as fractions)
"""
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.harness import DATA  # noqa: E402

model, eval_set, source = sys.argv[1], sys.argv[2], sys.argv[6]
ours, published, tolerance = (float(x) for x in sys.argv[3:6])
assert all(0 <= x <= 1 for x in (ours, published)), "NEDs are fractions in [0, 1]"
now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
verdict = {"model": model, "eval_set": eval_set, "scorer": "own", "ours": ours, "published": published,
           "tolerance": tolerance, "status": "reproduced" if abs(ours - published) <= tolerance else "unreproduced",
           "source": source, "at": now, "verdict_at": now}
with open(DATA / "eval" / "baselines.jsonl", "a") as f:
    f.write(json.dumps(verdict) + "\n")
print(json.dumps(verdict))
