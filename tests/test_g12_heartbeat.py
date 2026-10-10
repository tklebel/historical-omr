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
