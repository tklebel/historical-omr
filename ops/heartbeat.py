"""G12: progress heartbeat measured in items, not liveness.

A stage calls `Heartbeat(stage, worker=...).beat(total_done)` as it works and `.finish()` at the end. `report()`
says, per stage, how many items were completed over the last window and when it was measured; a
running worker with no new items for `flat_after_s` is FLAT.
Files are per (stage, worker) (worker defaults to hostname-pid), so one stuck worker is FLAT even while
another worker of the same stage keeps beating. A process that is alive but stuck (or
SIGSTOPped) is therefore caught, because being alive earns nothing here.

usage: python ops/heartbeat.py [window_minutes] [flat_after_minutes]
       python ops/heartbeat.py --escalate [--flat-hours H]   prints only workers FLAT for >= H hours (default 2)
"""
import json
import os
import socket
import sys
import time
from pathlib import Path

DATA = Path(os.environ.get("OMR_DATA", Path(__file__).resolve().parent.parent / "data"))
KEEP = 500


def _path(stage: str, worker: str) -> Path:
    d = DATA / "heartbeat"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{stage}.{worker}.json"


class Heartbeat:
    def __init__(self, stage: str, worker: str | None = None):
        self.stage = stage
        self.worker = worker or f"{socket.gethostname()}-{os.getpid()}"
        self.path = _path(stage, self.worker)
        self.samples: list = []
        self.started = None        # first beat time and last progress time are kept apart from the capped samples
        self.last_progress = None
        self._write("running")

    def beat(self, total_done: int):
        now = time.time()
        if self.samples and total_done > self.samples[-1][1]:
            self.last_progress = now
        self.started = self.started or now
        self.samples = (self.samples + [[time.time(), total_done]])[-KEEP:]
        self._write("running")

    def finish(self):
        self._write("finished")

    def _write(self, state: str):
        doc = {"stage": self.stage, "worker": self.worker, "state": state, "pid": os.getpid(), "host": socket.gethostname(),
               "started": min([t for t in (self.started, self.samples[0][0] if self.samples else None) if t] or [time.time()]),
               "last_progress": self.last_progress, "samples": self.samples}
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
        from_samples = max((t for (t, n), (_, prev) in zip(s[1:], s[:-1]) if n > prev), default=d["started"])
        last_progress = max(from_samples, d.get("last_progress") or 0)
        flat = d["state"] == "running" and now - last_progress > flat_after_s
        out.append({"stage": d["stage"], "worker": d["worker"], "state": "FLAT" if flat else d["state"], "total": total,
                    "done_in_window": in_window, "last_progress_age_s": round(now - last_progress),
                    "as_of": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now)), "window_s": window_s})
    return out


def _line(r: dict) -> str:
    return (f"as of {r['as_of']} over {r['window_s']/60:.0f} min: {r['stage']}/{r['worker']} {r['state']}, "
            f"+{r['done_in_window']} items (total {r['total']}), last progress {r['last_progress_age_s']} s ago")


def escalations(report: list[dict], flat_hours: float) -> list[str]:
    """Lines for workers that are FLAT and have made no progress for at least `flat_hours`."""
    return [_line(r) for r in report if r["state"] == "FLAT" and r["last_progress_age_s"] >= flat_hours * 3600]


if __name__ == "__main__":
    args = sys.argv[1:]
    escalate = "--escalate" in args
    flat_hours = float(args[args.index("--flat-hours") + 1]) if "--flat-hours" in args else 2.0
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--flat-hours")]
    w = float(pos[0]) * 60 if len(pos) > 0 else 3600
    f = float(pos[1]) * 60 if len(pos) > 1 else 3600
    rep = report(w, f)
    for line in escalations(rep, flat_hours) if escalate else map(_line, rep):
        print(line)
