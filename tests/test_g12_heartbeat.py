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
