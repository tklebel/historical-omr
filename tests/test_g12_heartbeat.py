"""G12 proof: a SIGSTOPped stage is flagged FLAT within the window; a progressing or finished one is not."""
import importlib
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest

WORKER = r'''
import sys, time
sys.path.insert(0, sys.argv[1])
from ops.heartbeat import Heartbeat
hb = Heartbeat(sys.argv[2])
for i in range(1, 100000):
    hb.beat(i); time.sleep(0.05)
'''


@pytest.fixture
def hb(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    import ops.heartbeat as h
    return importlib.reload(h)


def test_sigstopped_stage_is_flagged(hb, tmp_path):
    repo = str(Path(__file__).resolve().parent.parent)
    env = dict(os.environ, OMR_DATA=str(tmp_path))
    procs = {n: subprocess.Popen([sys.executable, "-c", WORKER, repo, n], env=env) for n in ("stuck", "busy")}
    try:
        time.sleep(1.0)
        os.kill(procs["stuck"].pid, signal.SIGSTOP)
        time.sleep(2.0)
        r = {x["stage"]: x for x in hb.report(window_s=1.0, flat_after_s=1.0)}
        assert r["stuck"]["state"] == "FLAT" and r["stuck"]["done_in_window"] == 0
        assert r["busy"]["state"] == "running" and r["busy"]["done_in_window"] > 5
    finally:
        for p in procs.values():
            os.kill(p.pid, signal.SIGKILL)
            p.wait()


def test_finished_stage_is_not_flat(hb):
    h = hb.Heartbeat("done-stage")
    h.beat(10)
    h.finish()
    r = hb.report(window_s=1, flat_after_s=0, now=time.time() + 100)
    assert r[0]["state"] == "finished"


def test_alive_but_not_progressing_is_flat(hb):
    h = hb.Heartbeat("spinning")
    h.beat(50)
    t0 = time.time()
    h.samples = [[t0 - 100, 50]] + [[t0 - 100 + k * 10, 50] for k in range(1, 10)]  # beats, no new items
    h._write("running")
    r = hb.report(window_s=60, flat_after_s=60, now=t0)
    assert r[0]["state"] == "FLAT" and r[0]["done_in_window"] == 0


def test_one_stuck_worker_is_flat_while_another_beats_on_the_same_stage(hb):
    now = time.time()
    stuck, busy = hb.Heartbeat("ocr", worker="w1"), hb.Heartbeat("ocr", worker="w2")
    stuck.samples = [[now - 7200 + k * 60, 5] for k in range(100)]  # beating, no new items for 2 h
    stuck._write("running")
    busy.samples = [[now - 60 * k, 1000 - k] for k in range(60, 0, -1)]  # always new items
    busy._write("running")
    r = {x["worker"]: x for x in hb.report(window_s=600, flat_after_s=1800, now=now)}
    assert set(r) == {"w1", "w2"} and all(x["stage"] == "ocr" for x in r.values())
    assert r["w1"]["state"] == "FLAT" and r["w2"]["state"] == "running"


def test_default_worker_is_host_and_pid(hb):
    import socket
    h = hb.Heartbeat("solo")
    assert h.worker == f"{socket.gethostname()}-{os.getpid()}"


def test_escalations_lists_only_long_flat_workers(hb):
    now = time.time()
    a, b, c = (hb.Heartbeat("ocr", worker=w) for w in ("long", "short", "fine"))
    for h, age in ((a, 3 * 3600), (b, 1800)):
        h.samples = [[now - age, 1], [now - age + 10, 1]]
        h._write("running")
    c.beat(1)
    rep = hb.report(window_s=600, flat_after_s=900, now=now)
    lines = hb.escalations(rep, flat_hours=2)
    assert len(lines) == 1 and "long" in lines[0] and "FLAT" in lines[0]
    assert hb.escalations([], flat_hours=2) == []


def test_escalate_flag_prints_only_escalation_lines(hb, tmp_path):
    repo = str(Path(__file__).resolve().parent.parent)
    now = time.time()
    h = hb.Heartbeat("ocr", worker="long")
    h.samples = [[now - 4 * 3600, 1], [now - 4 * 3600 + 10, 1]]
    h._write("running")
    hb.Heartbeat("ocr", worker="ok").beat(1)
    env = dict(os.environ, OMR_DATA=str(tmp_path))
    out = subprocess.run([sys.executable, f"{repo}/ops/heartbeat.py", "--escalate"], env=env,
                         capture_output=True, text=True, check=True).stdout.strip().splitlines()
    assert len(out) == 1 and "long" in out[0] and "FLAT" in out[0]


def test_finished_worker_is_never_escalated(hb):
    now = time.time()
    h = hb.Heartbeat("ocr", worker="done")
    h.samples = [[now - 5 * 3600, 1], [now - 5 * 3600 + 10, 1]]
    h._write("finished")
    assert hb.escalations(hb.report(window_s=600, flat_after_s=900, now=now), flat_hours=2) == []


def _beat_every_5s_for_3h_without_progress(hb, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="hang")
    h.beat(7)
    for _ in range(3 * 3600 // 5):
        clock[0] += 5
        h.beat(7)
    return clock[0]


def test_stuck_worker_that_keeps_beating_for_3h_has_true_age_and_escalates(hb, monkeypatch):
    now = _beat_every_5s_for_3h_without_progress(hb, monkeypatch)
    rep = hb.report(window_s=600, flat_after_s=900, now=now)
    assert abs(rep[0]["last_progress_age_s"] - 10800) <= 5
    assert len(hb.escalations(rep, flat_hours=2)) == 1


def test_history_is_capped_but_progress_time_survives_the_cap(hb, monkeypatch):
    now = _beat_every_5s_for_3h_without_progress(hb, monkeypatch)
    import json
    assert len(json.loads(hb._path("ocr", "hang").read_text())["samples"]) == hb.KEEP
    assert hb.report(now=now)[0]["last_progress_age_s"] > 10000


def test_progress_after_a_long_stall_resets_the_age(hb, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="w")
    h.beat(1)
    for _ in range(1000):
        clock[0] += 5
        h.beat(1)
    clock[0] += 5
    h.beat(2)
    for _ in range(600):
        clock[0] += 5
        h.beat(2)
    assert hb.report(now=clock[0])[0]["last_progress_age_s"] == 3000


def test_window_count_survives_history_cap_for_a_busy_worker(hb, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="busy")
    for i in range(1, 721):          # 1 h, one item every 5 s
        clock[0] += 5
        h.beat(i)
    r = hb.report(window_s=600, flat_after_s=900, now=clock[0])[0]
    assert r["done_in_window"] == 120 and r["state"] == "running"


# ---- B7 (audit round 3): the window count must not depend on the capped sample history -----------

def test_window_count_is_exact_when_window_is_longer_than_the_sample_history(hb, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="busy")
    for i in range(1, 2001):         # 1 item per 5 s, 2.8 h: far more beats than KEEP
        clock[0] += 5
        h.beat(i)
    assert 2000 > hb.KEEP
    r = hb.report(window_s=3600, flat_after_s=3600, now=clock[0])[0]
    assert r["done_in_window"] == 720 and r["total"] == 2000 and r["state"] == "running"


def test_progress_then_3h_stuck_reports_zero_items_flat_and_the_escalation_says_plus_zero(hb, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="hang")
    for i in range(100):
        h.beat(i)
        clock[0] += 5
    for _ in range(3 * 3600 // 5):
        h.beat(99)
        clock[0] += 5
    rep = hb.report(window_s=3600, flat_after_s=3600, now=clock[0])
    assert rep[0]["done_in_window"] == 0 and rep[0]["state"] == "FLAT", rep
    lines = hb.escalations(rep, flat_hours=2)
    assert len(lines) == 1 and "+0 items" in lines[0] and "FLAT" in lines[0], lines


def test_checkpoint_history_is_bounded(hb, monkeypatch):
    import json
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="long")
    for i in range(1, 6000):
        clock[0] += 60
        h.beat(i)
    n = len(json.loads(hb._path("ocr", "long").read_text())["checkpoints"])
    assert n <= hb.MAX_WINDOW_S / hb.CHECKPOINT_EVERY_S + 2, n
    assert hb.report(window_s=3600, now=clock[0])[0]["done_in_window"] == 60


def test_window_edge_just_before_progress_resumes_after_a_stall_is_not_smeared(hb, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="resumes")
    h.beat(1)
    for _ in range(2000):            # long stall, beating every 5 s
        clock[0] += 5
        h.beat(1)
    last_stalled_beat = clock[0]
    for i in range(2, 1002):         # then 1 item per 5 s: more beats than KEEP
        clock[0] += 5
        h.beat(i)
    r = hb.report(window_s=clock[0] - last_stalled_beat, now=clock[0])[0]
    assert r["done_in_window"] == 1000, r   # total 1001, and it was still 1 at the edge


def test_short_window_after_a_burst_counts_zero_not_an_interpolated_share(hb, monkeypatch):
    """Inside one checkpoint interval the recent samples are the only resolution: a burst then 40 s idle is +0 over 30 s."""
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="burst")
    h.beat(0)
    for i in range(1, 11):           # 100 items in 10 s
        clock[0] += 1
        h.beat(i * 10)
    for _ in range(40):              # then 40 s of beats with no progress
        clock[0] += 1
        h.beat(100)
    r = hb.report(window_s=30, flat_after_s=3600, now=clock[0])[0]
    assert r["done_in_window"] == 0 and r["total"] == 100, r


# ---- B11 (audit round 4): resumed workers, over-long windows -----------------------------------------

def test_resumed_worker_is_credited_only_from_its_first_beat(hb, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="resumed")
    for i in range(360):             # resumes at a cumulative 5000, then 1 item per 5 s for 30 min
        h.beat(5000 + i)
        clock[0] += 5
    r = hb.report(window_s=3600, flat_after_s=3600, now=clock[0])[0]
    assert r["done_in_window"] == 359 and r["total"] == 5359, r


def test_window_longer_than_max_is_refused_not_overstated(hb, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="long")
    for i in range(1, 30 * 60):      # 30 h, 1 item per minute
        clock[0] += 60
        h.beat(i)
    assert hb.report(window_s=hb.MAX_WINDOW_S, now=clock[0])[0]["done_in_window"] == 1440
    with pytest.raises(ValueError, match="window"):
        hb.report(window_s=hb.MAX_WINDOW_S + 1, now=clock[0])


def test_checkpoints_older_than_max_window_are_dropped_but_one_edge_is_kept(hb, monkeypatch):
    """N42: the trim must keep the newest checkpoint at or before the cutoff as the window's left edge."""
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="trim")
    for i in range(1, 26 * 60):      # 26 h, one beat and one item per minute
        clock[0] += 60
        h.beat(i)
    cutoff = clock[0] - hb.MAX_WINDOW_S
    assert h.checkpoints[0][0] <= cutoff < h.checkpoints[1][0]
    assert hb.report(window_s=hb.MAX_WINDOW_S, now=clock[0])[0]["done_in_window"] == 1440


def test_threads_writing_the_same_heartbeat_file_do_not_collide_on_the_temp(hb):
    """B18: the temp name was per process, so two threads' renames raced (FileNotFoundError)."""
    import threading
    errors = []

    def go():
        try:
            h = hb.Heartbeat("ocr", worker="shared")
            for i in range(200):
                h.beat(i)
        except Exception as e:
            errors.append(e)
    ts = [threading.Thread(target=go) for _ in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert not errors, errors[:2]


# ---- B11/B12 (audit round 5): resume under the same id, resume under a new id, checkpoint resolution ----

def test_resume_under_the_same_worker_id_keeps_the_earlier_history(hb, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="w")
    for i in range(1, 180):          # first run: 179 items, then it is killed
        clock[0] += 5
        h.beat(i)
    clock[0] += 60
    h = hb.Heartbeat("ocr", worker="w")   # restarted under the same id, continues the cumulative count
    for i in range(180, 660):
        clock[0] += 5
        h.beat(i)
    r = hb.report(window_s=3600, flat_after_s=3600, now=clock[0])[0]
    assert r["total"] == 659 and r["done_in_window"] == 658, r   # counted from the very first beat, not from the restart


def test_resume_under_a_new_id_can_retire_the_old_worker_so_it_is_not_flat(hb):
    now = time.time()
    old = hb.Heartbeat("ocr", worker="old")
    old.samples = [[now - 4 * 3600, 5], [now - 4 * 3600 + 10, 5]]
    old._write("running")                                   # killed 4 h ago, no clean end
    assert hb.escalations(hb.report(window_s=600, flat_after_s=900, now=now), flat_hours=2)   # the false alarm
    hb.Heartbeat("ocr", worker="new", supersedes=["old"]).beat(5)
    rep = {r["worker"]: r for r in hb.report(window_s=600, flat_after_s=900, now=now)}
    assert rep["old"]["state"] == "superseded" and rep["new"]["state"] == "running"
    assert hb.escalations(list(rep.values()), flat_hours=2) == []


def test_retire_command_marks_a_dead_worker_and_refuses_a_missing_one(hb, tmp_path):
    repo = str(Path(__file__).resolve().parent.parent)
    now = time.time()
    h = hb.Heartbeat("ocr", worker="dead")
    h.samples = [[now - 4 * 3600, 1], [now - 4 * 3600 + 10, 1]]
    h._write("running")
    env = dict(os.environ, OMR_DATA=str(tmp_path))
    subprocess.run([sys.executable, f"{repo}/ops/heartbeat.py", "--retire", "ocr", "dead"], env=env, check=True)
    assert hb.report(window_s=600, flat_after_s=900, now=now)[0]["state"] == "superseded"
    bad = subprocess.run([sys.executable, f"{repo}/ops/heartbeat.py", "--retire", "ocr", "nobody"], env=env, capture_output=True)
    assert bad.returncode != 0


def test_window_edge_is_exact_when_the_samples_no_longer_reach_it(hb, monkeypatch):
    """Beats every 60 s for 10 h, all 600 items in minutes 60-70. A window edge at 1.5 h is past the sample history
    (500 beats), so it is read from the checkpoints: with checkpoints 1 h apart the burst is smeared over the hour (~300 counted)."""
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="burst")
    for minute in range(1, 601):
        clock[0] += 60
        h.beat(min(max(minute - 60, 0), 10) * 60)
    r = hb.report(window_s=8.5 * 3600, flat_after_s=10**9, now=clock[0])[0]
    assert r["total"] == 600 and r["done_in_window"] == 0, r


def test_resume_under_the_same_id_keeps_the_true_age_of_the_last_progress(hb, monkeypatch):
    clock = [1_000_000.0]
    monkeypatch.setattr(hb.time, "time", lambda: clock[0])
    h = hb.Heartbeat("ocr", worker="w")
    h.beat(1)
    clock[0] += 5
    h.beat(2)
    for _ in range(3 * 3600 // 5):     # stuck 3 h, beating: far more beats than KEEP
        clock[0] += 5
        h.beat(2)
    h = hb.Heartbeat("ocr", worker="w")   # restarted, still no new item
    clock[0] += 5
    h.beat(2)
    assert hb.report(window_s=600, flat_after_s=900, now=clock[0])[0]["last_progress_age_s"] > 10000
