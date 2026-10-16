"""One number per call, for the trainboard spec (trainboard/collector/specs/historical-omr.yaml). Read-only and fast:
reads the download ledgers (status "done" rows), the storage budget cache and stored test-tier eval results; never
walks the image tree.

usage: python3 ops/board.py books|pages <library> | gb | ned <model> <eval_set>
"""
import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def done(stage: str) -> int:
    """Distinct items with a "done" row in a stage ledger (a retried item has several rows)."""
    keys = set()
    for p in (DATA / "ledger" / stage).glob("*.jsonl"):
        for line in open(p):
            if '"status": "done"' in line:
                keys.add(line[9:line.index('"', 10)])  # the "item" field, always first
    return len(keys)


what = sys.argv[1]
if what in ("books", "pages"):
    print(done(f"scans_{'items' if what == 'books' else 'pages'}_{sys.argv[2]}"))
elif what == "gb":
    print(round(json.loads((DATA / "budget" / "usage.json").read_text())["bytes"] / 1e9, 1))
elif what == "ned":
    print(round(json.loads((DATA / "eval" / "results" / sys.argv[2] / f"{sys.argv[3]}.test.json").read_text())["omr_ned"], 4))
else:
    sys.exit(__doc__)
