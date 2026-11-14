"""T124 (F3): fleet rule, big infrastructure starts at 5 req/s, +1 per 5 min while latency holds, cap 8, halve on 429/503 and hold 30 min.
Staged: an injected 503 halves the rate, holds it 30 min, then the ramp resumes."""
import time

from test_g4_polite import polite, server, big, _feed  # noqa: F401  (fixtures)


def test_big_host_starts_at_five(big, server):
    assert big._rate(server, big.state(server)) == 5.0


def test_small_host_starts_at_one(polite, server):
    c = polite.Polite(min_interval_s=1.0)
    assert c._rate(server, c.state(server)) == 1.0


def test_injected_503_halves_holds_then_ramps(big, server):
    _feed(big, server, 20)           # window full: start latency recorded, rate still 5
    assert big.state(server).get("rate", 5.0) == 5.0
    big._adapt_rate(server, 503, 0.1)
    st = big.state(server)
    assert st["rate"] == 2.5 and st["hold_until"] > time.time() + 1700
    _feed(big, server, 10)
    assert big.state(server)["rate"] == 2.5          # held, no ramp
    st = big.state(server); st["hold_until"] = time.time() - 1; big._save_state(server, st)   # 30 min later
    _feed(big, server, 3)
    assert big.state(server)["rate"] > 2.5


def test_ramp_reaches_the_cap_of_eight(big, server):
    _feed(big, server, 20 + 10)
    assert big.state(server)["rate"] == 8


def test_host_cap_from_the_fleet_budget_holds(big, server, polite, monkeypatch, tmp_path):   # Manager 2026-11-14: archive.org 3 req/s for this project
    f = tmp_path / "caps.tsv"; f.write_text(f"{server}\t3   # shared budget\n")
    monkeypatch.setattr(polite, "HOST_CAPS", f)
    assert big._rate(server, big.state(server)) == 3.0           # start = min(5, cap)
    _feed(big, server, 40)
    assert big.state(server).get("rate", 3.0) == 3.0              # never ramps past the cap
