"""G12: progress heartbeat measured in items, not liveness.

A stage calls `Heartbeat(stage, worker=...).beat(total_done)` as it works and `.finish()` at the end. `report()`
says, per stage, how many items were completed over the last window and when it was measured; a
running worker with no new items for `flat_after_s` is FLAT.
Files are per (stage, worker) (worker defaults to hostname-pid), so one stuck worker is FLAT even while
another worker of the same stage keeps beating. A process that is alive but stuck (or
SIGSTOPped) is therefore caught, because being alive earns nothing here.

usage: python ops/heartbeat.py [window_minutes] [flat_after_minutes]
       python ops/heartbeat.py --escalate [--flat-hours H]   prints only workers FLAT for >= H hours (default 2)
       python ops/heartbeat.py --retire STAGE WORKER         a worker that is gone for good stops reading FLAT
"""
import json
import os
import socket
import sys
import threading
import time
import uuid
from pathlib import Path

DATA = Path(os.environ.get("OMR_DATA", Path(__file__).resolve().parent.parent / "data"))
KEEP = 500                 # recent beats kept at full resolution
CHECKPOINT_EVERY_S = 60    # older history is kept as (time, total) checkpoints at least this far apart
MAX_WINDOW_S = 24 * 3600   # checkpoints older than this (bar one, as the left edge) are dropped; longer windows are not supported


def _path(stage: str, worker: str) -> Path:
    d = DATA / "heartbeat"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{stage}.{worker}.json"


class Heartbeat:
    def __init__(self, stage: str, worker: str | None = None, supersedes: list[str] = ()):
        """A restart under the same worker id continues the file's history. A restart under a new id passes the dead
        worker's id in `supersedes`, so its file stops reading FLAT (a worker that ended cleanly is never FLAT)."""
        self.stage = stage
        self.worker = worker or f"{socket.gethostname()}-{os.getpid()}"
        self.path = _path(stage, self.worker)
        self.samples: list = []
        self.checkpoints: list = []   # coarse (time, total) history; the window count is read from it, not from the capped samples
        self.started = None        # first beat time and last progress time are kept apart from the capped samples
        self.last_progress = None
        if self.path.exists():
            d = json.loads(self.path.read_text())
            self.samples, self.checkpoints = d["samples"], d["checkpoints"]
            self.started, self.last_progress = d["started"], d["last_progress"]
        for old in supersedes:
            retire(stage, old, superseded_by=self.worker)
        self._write("running")

    def beat(self, total_done: int):
        now = time.time()
        if self.samples and total_done > self.samples[-1][1]:
            self.last_progress = now
            prev = self.samples[-1]
            if self.checkpoints and prev[1] == self.checkpoints[-1][1] and prev[0] > self.checkpoints[-1][0]:
                self.checkpoints.append(prev)   # end of a flat stretch, so interpolation never smears a stall into progress
        self.started = self.started or now
        if not self.checkpoints or now - self.checkpoints[-1][0] >= CHECKPOINT_EVERY_S:
            self.checkpoints.append([now, total_done])
        cutoff = now - MAX_WINDOW_S
        while len(self.checkpoints) > 1 and self.checkpoints[1][0] <= cutoff:
            self.checkpoints.pop(0)
        self.samples = (self.samples + [[now, total_done]])[-KEEP:]
        self._write("running")

    def finish(self):
        self._write("finished")

    def _write(self, state: str):
        doc = {"stage": self.stage, "worker": self.worker, "state": state, "pid": os.getpid(), "host": socket.gethostname(),
               "started": min([t for t in (self.started, self.samples[0][0] if self.samples else None) if t] or [time.time()]),
               "last_progress": self.last_progress, "samples": self.samples, "checkpoints": self.checkpoints}
        tmp = self.path.with_name(f".{self.path.name}.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex[:6]}.tmp")
        tmp.write_text(json.dumps(doc))
        os.replace(tmp, self.path)


def retire(stage: str, worker: str, superseded_by: str = "operator"):
    """Mark a worker that is gone for good (killed, replaced under a new id): its file reads 'superseded', not FLAT."""
    p = _path(stage, worker)
    d = json.loads(p.read_text())   # FileNotFoundError for an unknown worker: a typo must not pass silently
    d.update(state="superseded", superseded_by=superseded_by)
    tmp = p.with_name(f".{p.name}.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex[:6]}.tmp")
    tmp.write_text(json.dumps(d))
    os.replace(tmp, p)


def _total_at(points: list, x: float) -> float:
    """Items done at time x, interpolated between the surrounding (time, total) points; 0 before the first."""
    left = [p for p in points if p[0] <= x]
    if not left:
        return 0
    (t0, n0) = left[-1]
    right = [p for p in points if p[0] > x]
    if not right:
        return n0
    (t1, n1) = right[0]
    return n0 + (n1 - n0) * (x - t0) / (t1 - t0)


def report(window_s: float = 3600, flat_after_s: float = 3600, now: float | None = None) -> list[dict]:
    if window_s > MAX_WINDOW_S:
        raise ValueError(f"window {window_s/3600:.1f} h is longer than the {MAX_WINDOW_S/3600:.0f} h of history kept")
    now = now or time.time()
    out = []
    for p in sorted((DATA / "heartbeat").glob("*.json")):
        d = json.loads(p.read_text())
        s = d["samples"]
        total = s[-1][1] if s else 0
        points = sorted(d.get("checkpoints", []) + s)
        # a window reaching back before the worker's first beat counts from that beat: a resumed worker's cumulative count is not this window's work
        in_window = round(total - _total_at(points, max(now - window_s, points[0][0] if points else 0)))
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
    if args[:1] == ["--retire"]:
        retire(args[1], args[2])
        sys.exit(0)
    escalate = "--escalate" in args
    flat_hours = float(args[args.index("--flat-hours") + 1]) if "--flat-hours" in args else 2.0
    pos = [a for i, a in enumerate(args) if not a.startswith("--") and (i == 0 or args[i - 1] != "--flat-hours")]
    w = float(pos[0]) * 60 if len(pos) > 0 else 3600
    f = float(pos[1]) * 60 if len(pos) > 1 else 3600
    rep = report(w, f)
    for line in escalations(rep, flat_hours) if escalate else map(_line, rep):
        print(line)
