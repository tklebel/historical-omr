"""G2: storage budget with reservations.

Every download or job reserves bytes BEFORE it writes. A reservation is refused when
measured usage + open reservations + request would cross the pause line (80% of budget), or when the
filesystem itself is under 5% free. The first refusal at the pause line sends one email; further
refusals do not, until someone clears data/budget/PAUSED.

Usage is `du -sb` of the project directory — the number our 1 TB allowance is charged against.
`df` on the NFS mount reports the whole 364 TB shared filesystem and is not our number.
"""
import fcntl
import json
import os
import socket
import subprocess
import threading
import time
import uuid
from contextlib import contextmanager
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("OMR_DATA", PROJECT / "data"))
BUDGET = int(float(os.environ.get("OMR_BUDGET_BYTES", 1e12)))
PAUSE_AT = 0.80
FS_MIN_FREE = float(os.environ.get("OMR_FS_MIN_FREE", 0.05))
NOTIFY = os.environ.get("OMR_NOTIFY", str(Path.home() / "claude-code-config/bin/notify.sh"))
MEASURE_MAX_AGE_S = 600


def max_reservation_age_s() -> float:
    return float(os.environ.get("OMR_RESERVATION_MAX_AGE_S", 48 * 3600))


class BudgetRefused(Exception):
    pass


def _dir() -> Path:
    d = DATA / "budget"
    d.mkdir(parents=True, exist_ok=True)
    return d


@contextmanager
def _locked():
    with open(_dir() / "lock", "a") as f:  # flock locks the open file, so threads (each with its own open) exclude each other; lockf is per process
        fcntl.flock(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.flock(f, fcntl.LOCK_UN)


def _tmp_for(p: Path) -> Path:
    return p.with_name(f".{p.name}.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex[:6]}.tmp")


def _load() -> dict:
    p = _dir() / "reservations.json"
    return json.loads(p.read_text()) if p.exists() else {}


def _save(res: dict):
    p = _dir() / "reservations.json"
    tmp = _tmp_for(p)
    tmp.write_text(json.dumps(res, indent=1, sort_keys=True))
    os.replace(tmp, p)


def _du(root: Path) -> int:
    out = subprocess.run(["du", "-sb", str(root)], capture_output=True, text=True)
    # du exits 1 when a file vanishes mid-walk but still prints the total; fail only without a number
    if out.returncode not in (0, 1) or not out.stdout.split() or not out.stdout.split()[0].isdigit():
        raise RuntimeError(f"du -sb {root} gave no number (exit {out.returncode}): {out.stderr[:200]}")
    return int(out.stdout.split()[0])


def _mark_changed():
    """Stamp the last release (a grant needs no stamp: its bytes stay reserved until the release): a du that began before it saw the old tree."""
    tmp = _tmp_for(_dir() / "changed_at")
    tmp.write_text(str(time.time()))
    os.replace(tmp, _dir() / "changed_at")


def _released_since(t: float) -> int:
    """Bytes of every reservation released at or after time t (releases.jsonl, written under the lock by release())."""
    p = _dir() / "releases.jsonl"
    if not p.exists():
        return 0
    return sum(r["bytes"] for r in map(json.loads, p.read_text().splitlines()) if r["at"] >= t)


def _changed_at() -> float:
    p = _dir() / "changed_at"
    return float(p.read_text()) if p.exists() else 0.0


def measured_usage(root: Path = PROJECT, force: bool = False) -> int:
    """du -sb of the project dir, cached for MEASURE_MAX_AGE_S. A du that started before the last
    reservation change is stale (a download may have written and released meanwhile): it is neither cached nor returned."""
    cache = _dir() / "usage.json"
    if not force and cache.exists():
        c = json.loads(cache.read_text())
        # c["at"] > _changed_at(): a du that began before a release must not be served even if written after it
        if time.time() - c["at"] < MEASURE_MAX_AGE_S and c["root"] == str(root) and c["at"] > _changed_at():
            return c["bytes"]
    for _ in range(5):
        started = time.time()
        n = _du(root)
        if _changed_at() < started:
            tmp = _tmp_for(cache)
            tmp.write_text(json.dumps({"bytes": n, "at": started, "root": str(root)}))
            os.replace(tmp, cache)
            return n
    # Every walk overlapped a release (parallel downloads): the last du may have missed bytes written by jobs that
    # released during it, so add their whole reservations. An upper bound, never cached.
    return n + _released_since(started)


def _start_time(pid: int) -> str | None:
    """Field 22 of /proc/<pid>/stat (start time in clock ticks): with the pid, it names one process even after pid reuse."""
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[19]
    except FileNotFoundError:
        return None


def _holder() -> dict:
    return {"host": socket.gethostname(), "pid": os.getpid(), "start": _start_time(os.getpid())}


def _holder_alive(v: dict) -> bool | None:
    """True/False when the holder ran on this host; None when we cannot tell (another host, or a row without a holder)."""
    h = v.get("holder")
    if not h or h["host"] != socket.gethostname():
        return None
    return _start_time(h["pid"]) == h["start"]


def _is_live(v: dict, now: float, limit: float) -> bool:
    """A hold lasts as long as the process that took it (issue #13: a 3-day download kept its bytes); the age limit
    only applies where liveness cannot be checked."""
    alive = _holder_alive(v)
    return alive if alive is not None else now - v["at"] <= limit


def _split_expired(res: dict) -> tuple[dict, dict]:
    now, limit = time.time(), max_reservation_age_s()
    live = {k: v for k, v in res.items() if _is_live(v, now, limit)}
    return live, {k: v for k, v in res.items() if k not in live}


def fs_free_fraction(path: Path = DATA) -> float:
    st = os.statvfs(path)
    return st.f_bavail / st.f_blocks


def status(root: Path = PROJECT) -> dict:
    res, expired = _split_expired(_load())
    used, held = measured_usage(root), sum(r["bytes"] for r in res.values())
    log = _dir() / "expired.jsonl"
    return {"expired_open": {k: dict(v, age_s=int(time.time() - v["at"])) for k, v in expired.items()},
            "expired_purged_total": len(log.read_text().splitlines()) if log.exists() else 0,
            "used": used, "reserved": held, "budget": BUDGET, "pause_line": int(BUDGET * PAUSE_AT),
            "fraction": (used + held) / BUDGET, "fs_free": fs_free_fraction(),
            "paused": (_dir() / "PAUSED").exists(), "open_reservations": len(res)}


def reserve(owner: str, nbytes: int, root: Path = PROJECT) -> str:
    """Return a reservation id, or raise BudgetRefused."""
    measured_usage(root)  # refresh a stale cache BEFORE the global lock: du on a big tree can take minutes
    with _locked():
        if (_dir() / "PAUSED").exists():
            raise BudgetRefused("paused: remove data/budget/PAUSED after clearing space")
        res, expired = _split_expired(_load())
        if expired:  # a crashed job's bytes would otherwise be held forever (dead holder, or past the age limit)
            with open(_dir() / "expired.jsonl", "a") as f:
                for k, v in expired.items():
                    f.write(json.dumps(dict(v, id=k, purged_at=time.time())) + "\n")
            _save(res)
        used = measured_usage(root)
        held = sum(r["bytes"] for r in res.values())
        if fs_free_fraction() < FS_MIN_FREE:
            raise BudgetRefused(f"filesystem under {FS_MIN_FREE:.0%} free")
        if nbytes > BUDGET:
            raise BudgetRefused(f"{owner}: {nbytes} B exceeds the whole budget {BUDGET} B")
        if used + held + nbytes > BUDGET * PAUSE_AT:
            _pause(f"{owner} asked for {nbytes/1e9:.2f} GB; used {used/1e9:.2f} GB + reserved "
                   f"{held/1e9:.2f} GB would cross {PAUSE_AT:.0%} of {BUDGET/1e9:.0f} GB")
            raise BudgetRefused("pause line reached")
        rid = uuid.uuid4().hex[:12]
        res[rid] = {"owner": owner, "bytes": nbytes, "at": time.time(), "holder": _holder()}
        _save(res)
        return rid


def release(rid: str):
    """Call when the job has finished writing; its bytes then show up in measured usage instead.
    The stamp makes any cached usage that began before this release unusable (see measured_usage), so the next reservation re-measures rather than undercounting."""
    with _locked():
        res = _load()
        held = res.pop(rid, None)
        _save(res)
        if held:
            with open(_dir() / "releases.jsonl", "a") as f:
                f.write(json.dumps({"at": time.time(), "bytes": held["bytes"], "rid": rid}) + "\n")
        _mark_changed()


def _pause(reason: str):
    flag = _dir() / "PAUSED"
    if flag.exists():
        return
    flag.write_text(reason + "\n")
    subprocess.run([os.environ.get("OMR_NOTIFY", NOTIFY), "mail", f"historical-omr storage paused: {reason}. Downloads stop until "
                    f"data/budget/PAUSED is removed.", "historical-omr: storage at 80%"], check=False)


if __name__ == "__main__":
    print(json.dumps(status(), indent=1))
