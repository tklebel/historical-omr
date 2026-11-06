"""acquire fetch_log_cmd: exit 0 if ops/probe.py logged URL for grid task ID since START (any outcome, so a refused
probe counts; with --ok only a 200/206 answer counts), 1 if not.
usage: python data/sweep/acquire/fetch_log.py URL START ID [--ok]
"""
import json
import sys
from pathlib import Path

LOG = Path(__file__).resolve().parents[3] / "data" / "polite" / "probe_log.jsonl"


def norm(u: str) -> str:
    return u.strip().rstrip("/.").removeprefix("https://").removeprefix("http://")


def logged(url: str, start: str, task: str, ok: bool) -> bool:
    for r in map(json.loads, open(LOG)):
        if r.get("task") == task and r["t"] >= start and norm(url) in (norm(r["url"]), norm(r.get("final_url") or "")):
            if not ok or r.get("status") in (200, 206):
                return True
    return False


if __name__ == "__main__":
    sys.exit(0 if logged(*sys.argv[1:4], ok="--ok" in sys.argv[4:]) else 1)
