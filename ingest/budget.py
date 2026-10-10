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
import subprocess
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


class BudgetRefused(Exception):
    pass


def _dir() -> Path:
    d = DATA / "budget"
    d.mkdir(parents=True, exist_ok=True)
    return d


@contextmanager
def _locked():
    with open(_dir() / "lock", "a") as f:
        fcntl.lockf(f, fcntl.LOCK_EX)
        try:
            yield
        finally:
            fcntl.lockf(f, fcntl.LOCK_UN)


def _load() -> dict:
    p = _dir() / "reservations.json"
    return json.loads(p.read_text()) if p.exists() else {}


def _save(res: dict):
    p = _dir() / "reservations.json"
    tmp = p.with_name(f".{p.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(res, indent=1, sort_keys=True))
    os.replace(tmp, p)


def measured_usage(root: Path = PROJECT, force: bool = False) -> int:
    """du -sb of the project dir, cached for MEASURE_MAX_AGE_S."""
    cache = _dir() / "usage.json"
    if not force and cache.exists():
        c = json.loads(cache.read_text())
        if time.time() - c["at"] < MEASURE_MAX_AGE_S and c["root"] == str(root):
            return c["bytes"]
    out = subprocess.run(["du", "-sb", str(root)], capture_output=True, text=True, check=True)
    n = int(out.stdout.split()[0])
    cache.write_text(json.dumps({"bytes": n, "at": time.time(), "root": str(root)}))
    return n


def fs_free_fraction(path: Path = DATA) -> float:
    st = os.statvfs(path)
    return st.f_bavail / st.f_blocks


def status(root: Path = PROJECT) -> dict:
    res = _load()
    used, held = measured_usage(root), sum(r["bytes"] for r in res.values())
    return {"used": used, "reserved": held, "budget": BUDGET, "pause_line": int(BUDGET * PAUSE_AT),
            "fraction": (used + held) / BUDGET, "fs_free": fs_free_fraction(),
            "paused": (_dir() / "PAUSED").exists(), "open_reservations": len(res)}


def reserve(owner: str, nbytes: int, root: Path = PROJECT) -> str:
    """Return a reservation id, or raise BudgetRefused."""
    with _locked():
        res = _load()
        used = measured_usage(root, force=True)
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
        res[rid] = {"owner": owner, "bytes": nbytes, "at": time.time()}
        _save(res)
        return rid


def release(rid: str):
    """Call when the job has finished writing; its bytes then show up in measured usage instead."""
    with _locked():
        res = _load()
        res.pop(rid, None)
        _save(res)


def _pause(reason: str):
    flag = _dir() / "PAUSED"
    if flag.exists():
        return
    flag.write_text(reason + "\n")
    subprocess.run([NOTIFY, "mail", f"historical-omr storage paused: {reason}. Downloads stop until "
                    f"data/budget/PAUSED is removed.", "historical-omr: storage at 80%"], check=False)


if __name__ == "__main__":
    print(json.dumps(status(), indent=1))
