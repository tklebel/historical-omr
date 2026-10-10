"""G12: progress heartbeat measured in items, not liveness.

A stage calls `Heartbeat(stage).beat(total_done)` as it works and `.finish()` at the end. `report()`
says, per stage, how many items were completed over the last window and when it was measured; a
running stage with no new items for `flat_after_s` is FLAT. A process that is alive but stuck (or
SIGSTOPped) is therefore caught, because being alive earns nothing here.

usage: python ops/heartbeat.py [window_minutes] [flat_after_minutes]
"""
import json
import os
import socket
import sys
import time
from pathlib import Path

DATA = Path(os.environ.get("OMR_DATA", Path(__file__).resolve().parent.parent / "data"))
KEEP = 500


def _path(stage: str) -> Path:
    d = DATA / "heartbeat"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{stage}.json"


class Heartbeat:
    def __init__(self, stage: str):
        self.stage, self.path = stage, _path(stage)
        self.samples: list = []
        self._write("running")

    def beat(self, total_done: int):
        self.samples = (self.samples + [[time.time(), total_done]])[-KEEP:]
        self._write("running")

    def finish(self):
        self._write("finished")

    def _write(self, state: str):
        doc = {"stage": self.stage, "state": state, "pid": os.getpid(), "host": socket.gethostname(),
               "started": self.samples[0][0] if self.samples else time.time(), "samples": self.samples}
        tmp = self.path.with_name(f".{self.path.name}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(doc))
        os.replace(tmp, self.path)


def report(window_s: float = 3600, flat_after_s: float = 3600, now: float | None = None) -> list[dict]:
    now = now or time.time()
    out = []
    for p in sorted((DATA / "heartbeat").glob("*.json")):
        d = json.loads(p.read_text())
        s = d["samples"]
        total = s[-1][1] if s else 0
        before = [n for t, n in s if t <= now - window_s]
        in_window = total - (before[-1] if before else 0)
        last_progress = max((t for (t, n), (_, prev) in zip(s[1:], s[:-1]) if n > prev),
                            default=s[0][0] if s else d["started"])
        flat = d["state"] == "running" and now - last_progress > flat_after_s
        out.append({"stage": d["stage"], "state": "FLAT" if flat else d["state"], "total": total,
                    "done_in_window": in_window, "last_progress_age_s": round(now - last_progress),
                    "as_of": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), "window_s": window_s})
    return out


if __name__ == "__main__":
    w = float(sys.argv[1]) * 60 if len(sys.argv) > 1 else 3600
    f = float(sys.argv[2]) * 60 if len(sys.argv) > 2 else 3600
    for r in report(w, f):
        print(f"as of {r['as_of']} over {r['window_s']/60:.0f} min: {r['stage']} {r['state']}, "
              f"+{r['done_in_window']} items (total {r['total']}), last progress {r['last_progress_age_s']} s ago")
