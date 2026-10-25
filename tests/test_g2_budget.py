"""G2 proofs: an over-budget reservation is refused; crossing 80% pauses and mails exactly once."""
import importlib
import json

import pytest


@pytest.fixture
def budget(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path / "data"))
    monkeypatch.setenv("OMR_BUDGET_BYTES", str(10**9))  # fake 1 GB budget
    mails = tmp_path / "mails.log"
    stub = tmp_path / "notify.sh"
    stub.write_text(f'#!/bin/bash\necho "$@" >> {mails}\n')
    stub.chmod(0o755)
    monkeypatch.setenv("OMR_NOTIFY", str(stub))
    monkeypatch.setenv("OMR_FS_MIN_FREE", "0")  # artemis / is 96% full; tested separately below
    import ingest.budget as b
    b = importlib.reload(b)
    b._mails = mails
    return b


def test_two_gb_request_refused_on_one_gb_budget(budget, tmp_path):
    with pytest.raises(budget.BudgetRefused, match="whole budget"):
        budget.reserve("big-download", 2 * 10**9, root=tmp_path)
    assert not budget.status(root=tmp_path)["paused"]  # one bad request must not pause everything


def test_reservations_count_against_budget(budget, tmp_path):
    budget.reserve("a", 500 * 10**6, root=tmp_path)
    with pytest.raises(budget.BudgetRefused):  # 500 + 400 MB > 800 MB pause line
        budget.reserve("b", 400 * 10**6, root=tmp_path)


def test_filling_past_80_percent_pauses_and_mails_once(budget, tmp_path):
    with open(tmp_path / "fill.bin", "wb") as f:  # sparse: du -sb counts 790 MB, the disk spends ~0
        f.truncate(790 * 10**6)
    budget.reserve("small", 5 * 10**6, root=tmp_path)            # 795 MB: still under
    for _ in range(3):
        with pytest.raises(budget.BudgetRefused):
            budget.reserve("next", 20 * 10**6, root=tmp_path)
    assert budget.status(root=tmp_path)["paused"]
    assert len(budget._mails.read_text().splitlines()) == 1


def test_nearly_full_filesystem_refuses(budget, tmp_path, monkeypatch):
    monkeypatch.setattr(budget, "FS_MIN_FREE", 1.01)  # no filesystem is ever 101% free
    with pytest.raises(budget.BudgetRefused, match="filesystem"):
        budget.reserve("tiny", 1, root=tmp_path)


def test_release_frees_the_bytes(budget, tmp_path):
    rid = budget.reserve("a", 500 * 10**6, root=tmp_path)
    budget.release(rid)
    assert budget.status(root=tmp_path)["open_reservations"] == 0
    budget.reserve("b", 400 * 10**6, root=tmp_path)  # would be refused if a's bytes were still held


def test_reserve_refuses_while_paused(budget, tmp_path):
    (budget._dir() / "PAUSED").write_text("manual\n")
    with pytest.raises(budget.BudgetRefused, match="paused"):
        budget.reserve("tiny", 1, root=tmp_path)


def test_pause_mails_once_when_called_directly(budget):
    for _ in range(3):
        budget._pause("x")
    assert len(budget._mails.read_text().splitlines()) == 1


def held_elsewhere(budget):
    """Rewrite every hold as taken on another host, where liveness cannot be checked and the age limit applies."""
    res = budget._load()
    for v in res.values():
        v["holder"]["host"] = "another-host"
    budget._save(res)


def test_reservations_expire_and_are_logged(budget, tmp_path, monkeypatch):
    budget.reserve("crashed", 700 * 10**6, root=tmp_path)
    held_elsewhere(budget)
    monkeypatch.setenv("OMR_RESERVATION_MAX_AGE_S", "0")
    import time; time.sleep(0.01)
    st = budget.status(root=tmp_path)
    assert len(st["expired_open"]) == 1 and st["reserved"] == 0
    budget.reserve("next", 700 * 10**6, root=tmp_path)  # fits only because the stale hold is dropped
    assert budget.status(root=tmp_path)["expired_purged_total"] == 1


def fake_du(tmp_path, monkeypatch, body):
    d = tmp_path / "bin"; d.mkdir(exist_ok=True)
    (d / "du").write_text("#!/bin/bash\n" + body)
    (d / "du").chmod(0o755)
    monkeypatch.setenv("PATH", f"{d}:{os.environ['PATH']}")


import os


def test_reserve_uses_cached_measurement(budget, tmp_path, monkeypatch):
    calls = tmp_path / "du_calls"
    fake_du(tmp_path, monkeypatch, f'echo x >> {calls}\necho "1000\t$2"\n')
    for _ in range(3):
        budget.reserve("a", 1, root=tmp_path)
    assert len(calls.read_text().splitlines()) == 1


def test_du_exit_1_with_a_number_is_tolerated_without_a_number_fails(budget, tmp_path, monkeypatch):
    fake_du(tmp_path, monkeypatch, 'echo "du: cannot access: vanished" >&2\necho "1000\t$2"\nexit 1\n')
    assert budget.measured_usage(tmp_path, force=True) == 1000
    fake_du(tmp_path, monkeypatch, 'echo "du: boom" >&2\nexit 1\n')
    with pytest.raises(RuntimeError, match="no number"):
        budget.measured_usage(tmp_path, force=True)
    fake_du(tmp_path, monkeypatch, 'echo "garbage"\n')
    with pytest.raises(RuntimeError, match="no number"):
        budget.measured_usage(tmp_path, force=True)


def test_release_does_not_hide_the_written_bytes(budget, tmp_path):
    budget.measured_usage(root=tmp_path, force=True)              # cache says ~0 used
    rid = budget.reserve("job", 700 * 10**6, root=tmp_path)
    with open(tmp_path / "written.bin", "wb") as f:               # the job writes what it reserved
        f.truncate(700 * 10**6)
    budget.release(rid)
    with pytest.raises(budget.BudgetRefused):                     # 700 MB on disk + 200 MB > 800 MB line
        budget.reserve("next", 200 * 10**6, root=tmp_path)


CHILD = '''
import sys, time, json, importlib
sys.path.insert(0, sys.argv[1])
import ingest.budget as b
real_save = b._save
b._save = lambda res: (time.sleep(0.05), real_save(res))  # widen the load->save window
while time.time() < float(sys.argv[2]):
    time.sleep(0.005)
got = []
for _ in range(3):
    try:
        got.append(b.reserve("child", 100 * 10**6, root=sys.argv[3]))
    except b.BudgetRefused:
        pass
print(len(got))
'''


def test_concurrent_processes_never_exceed_pause_line(budget, tmp_path, monkeypatch):
    import subprocess, sys, time
    from pathlib import Path
    # 6 processes x 3 asks of 100 MB against an 800 MB pause line: at most 8 may be granted in total
    start = time.time() + 4
    procs = [subprocess.Popen([sys.executable, "-c", CHILD, str(Path(budget.__file__).parent.parent),
                               str(start), str(tmp_path)], stdout=subprocess.PIPE, text=True) for _ in range(6)]
    granted = sum(int(p.communicate()[0]) for p in procs)
    assert 1 <= granted <= 8
    assert budget.status(root=tmp_path)["reserved"] <= 800 * 10**6


def test_usage_cache_expires(budget, tmp_path, monkeypatch):
    import time
    budget.measured_usage(tmp_path, force=True)
    with open(tmp_path / "late.bin", "wb") as f:
        f.truncate(300 * 10**6)
    assert budget.measured_usage(tmp_path) < 300 * 10**6            # still cached
    real = time.time
    monkeypatch.setattr(time, "time", lambda: real() + 3600)  # hard-coded, not the module constant
    assert budget.measured_usage(tmp_path) >= 300 * 10**6           # cache aged out: bytes written without a reservation seen


def test_stale_du_runs_outside_the_global_lock(budget, tmp_path, monkeypatch):
    import sys
    marker = tmp_path / "du_lock_probe"
    probe = (f"import fcntl; f = open('{budget._dir() / 'lock'}', 'a')\n"
             f"try:\n fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB); r = 'free'\n"
             f"except OSError:\n r = 'held'\n"
             f"open('{marker}', 'a').write(r + '\\n')\n")
    (tmp_path / "probe.py").write_text(probe)
    fake_du(tmp_path, monkeypatch, f'{sys.executable} {tmp_path}/probe.py\necho "1000\t$2"\n')
    budget.reserve("a", 1, root=tmp_path)   # cache empty: du has to run
    assert marker.read_text().split() == ["free"]


def test_reservation_expiry_boundary(budget, tmp_path, monkeypatch):
    """M07: a hold just past max age is purged, one just under is kept (time frozen, so no flake)."""
    now = 1_800_000_000.0
    monkeypatch.setattr(budget.time, "time", lambda: now)
    monkeypatch.setenv("OMR_RESERVATION_MAX_AGE_S", "100")
    budget._save({"old": {"owner": "o", "bytes": 1, "at": now - 101},
                  "young": {"owner": "y", "bytes": 1, "at": now - 99}})
    st = budget.status(root=tmp_path)
    assert list(st["expired_open"]) == ["old"] and st["open_reservations"] == 1
    budget.reserve("next", 1, root=tmp_path)  # purges on write
    assert {v["owner"] for v in budget._load().values()} == {"y", "next"}


def test_usage_cache_is_tied_to_the_measured_root(budget, tmp_path):
    """M10: a number cached for root A must not be returned for root B."""
    a, b = tmp_path / "a", tmp_path / "b"
    a.mkdir(); b.mkdir()
    with open(a / "big.bin", "wb") as f:
        f.truncate(300 * 10**6)
    assert budget.measured_usage(a) >= 300 * 10**6
    assert budget.measured_usage(b) < 10**6


def test_threads_in_one_process_lose_no_reservation(budget, tmp_path):
    """B18: lockf is per process and the temp name was per pid, so threads overwrote each other's saves."""
    import threading
    budget.measured_usage(root=tmp_path, force=True)
    for _ in range(5):
        budget.status(root=tmp_path)
        for p in budget._dir().glob("reservations.json"):
            p.unlink()
        granted, errors = [], []

        def go(i):
            try:
                granted.append(budget.reserve(f"t{i}", 90 * 10**6, root=tmp_path))
            except budget.BudgetRefused:
                pass
            except Exception as e:  # a crashed thread is also a failure
                errors.append(e)
        ts = [threading.Thread(target=go, args=(i,)) for i in range(8)]
        [t.start() for t in ts]; [t.join() for t in ts]
        assert not errors, errors
        assert len(granted) == 8 and set(budget._load()) == set(granted)  # 8 x 90 MB fits under the 800 MB line
        for rid in granted:
            budget.release(rid)


def test_threads_measuring_at_once_do_not_collide_on_the_cache_temp(budget, tmp_path):
    """B18: measured_usage writes its cache outside the lock; the temp name must differ per thread."""
    import threading
    errors = []

    def go():
        try:
            for _ in range(15):
                budget.measured_usage(root=tmp_path, force=True)
        except Exception as e:
            errors.append(e)
    ts = [threading.Thread(target=go) for _ in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert not errors, errors[:2]


def test_purge_of_expired_holds_is_saved_even_when_the_request_is_refused(budget, tmp_path, monkeypatch):
    """N09: a refused reserve must still persist the purge, or the same hold is logged as expired on every call."""
    budget.reserve("crashed", 10**6, root=tmp_path)
    held_elsewhere(budget)
    monkeypatch.setenv("OMR_RESERVATION_MAX_AGE_S", "0")
    import time; time.sleep(0.01)
    for _ in range(2):
        with pytest.raises(budget.BudgetRefused):
            budget.reserve("huge", 2 * 10**9, root=tmp_path)  # refused after the purge step
    assert budget._load() == {}
    assert len((budget._dir() / "expired.jsonl").read_text().splitlines()) == 1


def test_fs_free_fraction_uses_what_a_user_may_use_not_root_reserved_blocks(budget, monkeypatch):
    """N10: f_bavail (non-root) is the number that binds us; f_bfree includes blocks reserved for root."""
    from types import SimpleNamespace
    monkeypatch.setattr(budget.os, "statvfs", lambda p: SimpleNamespace(f_blocks=1000, f_bavail=20, f_bfree=300))
    assert budget.fs_free_fraction() == 0.02


def test_du_that_straddles_a_release_is_not_cached(budget, tmp_path, monkeypatch):
    """Round 5 B21: a du started before a download wrote and finished after release() used to cache the
    pre-download number (0 MB vs 500 MB true) for 10 minutes, so the next 450 MB reservation was granted."""
    rid = budget.reserve("downloader", 500 * 10**6, root=tmp_path)
    answers = iter([0, 500 * 10**6])      # first du saw the tree before the download; a later walk sees it after

    def slow_du(root):
        n = next(answers)
        if n == 0:                        # during the walk the download finishes and the reservation is released
            (tmp_path / "big.bin").write_bytes(b"")
            budget.release(rid)
        return n
    monkeypatch.setattr(budget, "_du", slow_du)
    assert budget.measured_usage(tmp_path, force=True) == 500 * 10**6   # walk saw 0, the release during it adds 500
    assert budget.measured_usage(tmp_path) == 500 * 10**6               # and the cached walk keeps adding it
    with pytest.raises(budget.BudgetRefused):                            # 500 used + 450 > 800 MB pause line
        budget.reserve("next", 450 * 10**6, root=tmp_path)


def test_release_after_the_walk_but_before_the_cache_write_is_still_counted(budget, tmp_path, monkeypatch):
    """du returns, then a download finishes and releases, THEN usage.json is written with the pre-download number.
    The next reserve must still count those bytes (0 MB walked vs 500 MB real)."""
    rid = budget.reserve("a", 500 * 10**6, root=tmp_path)
    (budget._dir() / "usage.json").unlink()  # cache expired: the next reserve runs du

    def du_then_release(root):
        if rid in budget._load():   # the walk saw no download; it finishes and releases right after
            budget.release(rid)
            return 0
        return 500 * 10**6          # any later walk sees the downloaded bytes
    monkeypatch.setattr(budget, "_du", du_then_release)
    with pytest.raises(budget.BudgetRefused):  # true usage 500 MB + 450 MB > 800 MB pause line
        budget.reserve("b", 450 * 10**6, root=tmp_path)


def test_hold_of_a_running_process_outlives_the_age_limit(budget, tmp_path, monkeypatch):
    """#13: a download still running past 48 h keeps its bytes; others cannot be granted the same space."""
    budget.reserve("long download", 700 * 10**6, root=tmp_path)   # held by this (live) test process
    monkeypatch.setenv("OMR_RESERVATION_MAX_AGE_S", "0")
    import time; time.sleep(0.01)
    assert budget.status(root=tmp_path)["reserved"] == 700 * 10**6
    with pytest.raises(budget.BudgetRefused):
        budget.reserve("next", 700 * 10**6, root=tmp_path)


def test_hold_of_a_dead_process_is_dropped_at_once(budget, tmp_path):
    import subprocess
    gone = subprocess.Popen(["true"])
    gone.wait()
    budget._save({"dead": {"owner": "crashed", "bytes": 700 * 10**6, "at": 9e18,   # young: only liveness can drop it
                           "holder": {"host": budget.socket.gethostname(), "pid": gone.pid, "start": "1"}}})
    assert list(budget.status(root=tmp_path)["expired_open"]) == ["dead"]
    budget.reserve("next", 700 * 10**6, root=tmp_path)


def test_reused_pid_does_not_keep_a_dead_hold(budget, tmp_path):
    import os
    me = budget._holder()
    budget._save({"old": {"owner": "o", "bytes": 1, "at": 9e18, "holder": dict(me, start=str(int(me["start"]) - 1))}})
    assert list(budget.status(root=tmp_path)["expired_open"]) == ["old"]
    assert me["pid"] == os.getpid()


def test_du_that_keeps_straddling_releases_adds_the_released_bytes_instead_of_failing(budget, tmp_path, monkeypatch):
    """Several downloads releasing every few seconds made every du straddle a release, and reserve() crashed
    (blb-karlsruhe canary, 2026-10-11). Now the last du counts plus every byte released since it began: an upper bound."""
    rids = [budget.reserve(f"d{i}", 100 * 10**6, root=tmp_path) for i in range(6)]
    calls = []

    def busy_du(root):
        calls.append(1)
        budget.release(rids[len(calls) - 1])   # one download finishes during every walk
        return 10 * 10**6
    monkeypatch.setattr(budget, "_du", busy_du)
    assert budget.measured_usage(tmp_path, force=True) == 10 * 10**6 + 100 * 10**6   # the du + the release during it
    assert len(calls) == 1                                                             # one walk, no retry loop


def test_reserve_release_cycles_run_du_once_per_cache_window(budget, tmp_path, monkeypatch):
    """Manager 2026-10-17: two downloaders reserving and releasing per book ran a du of the whole NFS tree on almost
    every book (each release invalidated the cache), a top source of artemis I/O stalls. Within the cache window the
    released bytes are added to the cached du instead."""
    calls = tmp_path / "du_calls"
    fake_du(tmp_path, monkeypatch, f'echo x >> {calls}\necho "1000\t$2"\n')
    for _ in range(5):
        budget.release(budget.reserve("book", 10 * 10**6, root=tmp_path))
    assert len(calls.read_text().splitlines()) == 1
    assert budget.measured_usage(tmp_path) == 1000 + 5 * 10 * 10**6   # cached du + every release since it began


def test_du_is_not_run_while_another_process_is_running_it(budget, tmp_path, monkeypatch):
    calls = tmp_path / "du_calls"
    fake_du(tmp_path, monkeypatch, f'echo x >> {calls}\necho "1000\t$2"\n')
    budget.measured_usage(tmp_path, force=True)
    import fcntl, time
    real = time.time
    monkeypatch.setattr(time, "time", lambda: real() + 3600)          # cache aged out
    with open(budget._dir() / "du.lock", "a") as held:                # another process is walking the tree
        fcntl.flock(held, fcntl.LOCK_EX)
        budget.release(budget.reserve("book", 10 * 10**6, root=tmp_path))
        assert budget.measured_usage(tmp_path) == 1000 + 10 * 10**6   # old du + releases since, no second walk
    assert len(calls.read_text().splitlines()) == 1


def test_baseline_manifest_means_no_tree_walk_and_actual_bytes_count(budget, monkeypatch):
    """Manager 2026-10-25: no full-tree du on NFS. With data/budget/baseline.json, usage = baseline + actual bytes released since."""
    import time
    monkeypatch.setattr(budget, "_du", lambda root: (_ for _ in ()).throw(AssertionError("du must not run")))
    (budget._dir() / "baseline.json").write_text(json.dumps({"bytes": 100_000_000, "at": time.time() - 10, "note": "test"}))
    rid = budget.reserve("t", 50_000_000)
    assert budget.measured_usage() == 100_000_000
    budget.release(rid, actual=7_000_000)
    assert budget.measured_usage() == 107_000_000
