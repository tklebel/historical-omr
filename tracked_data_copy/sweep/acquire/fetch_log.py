"""acquire fetch_log_cmd: exit 0 if ops/probe.py logged URL for grid task ID since START (any outcome, so a refused
probe counts; with --ok only a 200/206 answer counts), 1 if not logged, 2 if the command itself failed (crash, missing log).
usage: python data/sweep/acquire/fetch_log.py URL START ID [--ok]
"""
import json
import sys
import traceback
from pathlib import Path

LOG = Path(__file__).absolute().parents[3] / "data" / "polite" / "probe_log.jsonl"


def norm(u: str) -> str:
    return u.strip().rstrip("/.").removeprefix("https://").removeprefix("http://")


def logged(url: str, start: str, task: str, ok: bool) -> bool:
    for r in map(json.loads, open(LOG)):
        if r.get("task") == task and r["t"] >= start and norm(url) in (norm(r["url"]), norm(r.get("final_url") or "")):
            if not ok or r.get("status") in (200, 206):
                return True
    return False


if __name__ == "__main__":
    try:
        found = logged(*sys.argv[1:4], ok="--ok" in sys.argv[4:])
    except Exception:   # 11-07 audit F5: a crash exits 1 like Python does and read as "URL not logged"
        traceback.print_exc()
        sys.exit(2)
    sys.exit(0 if found else 1)
