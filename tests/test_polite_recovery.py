"""T122 (F1): a halved rate recovers after its hold, and the latency window survives between short processes
(archive.org sat at 0.1 req/s from 2026-10-27, rism.online from 2026-10-22: probe.py processes never reached the 20-answer window)."""
import time

from test_g4_polite import polite, server, big, _feed  # noqa: F401  (fixtures)


def _halved(c, host, rate):
    st = c.state(host)
    c._set_rate(host, st, rate, "test 429", hold=True)
    st["hold_until"] = time.time() - 1   # the hold is over
    st["rate_changed_at"] = time.time() - 120
    c._save_state(host, st)


def test_small_host_recovers_after_the_hold(polite, server):
    c = polite.Polite(min_interval_s=1.0)
    _halved(c, server, 0.1)
    for _ in range(6):
        c._adapt_rate(server, 200, 0.1)
    assert 0.1 < c.state(server)["rate"] <= 1.0


def test_recovery_waits_for_the_hold(polite, server):
    c = polite.Polite(min_interval_s=1.0)
    st = c.state(server)
    c._set_rate(server, st, 0.1, "test 429", hold=True)
    c._save_state(server, st)
    for _ in range(6):
        c._adapt_rate(server, 200, 0.1)
    assert c.state(server)["rate"] == 0.1


def test_big_host_ramps_across_short_processes(big, server, polite):
    for _ in range(40):   # each call is a fresh process: a new Polite with an empty in-memory window
        polite.Polite(min_interval_s=1.0)._adapt_rate(server, 200, 0.1)
    assert big.state(server).get("rate", 1.0) > 1.0
