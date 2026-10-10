"""G4 proofs: 429 backs off then trips and stops; unlisted host refused; robots disallow respected;
unreachable robots means proceed; the per-host interval holds."""
import importlib
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

HITS = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append((self.path, time.time()))
        if self.path == "/robots.txt":
            body, code = b"User-agent: *\nDisallow: /private\n", 200
        elif self.path.startswith("/limited"):
            body, code = b"slow down", 429
        else:
            body, code = b"ok", 200
        self.send_response(code)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture
def server():
    s = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    HITS.clear()
    yield f"127.0.0.1:{s.server_address[1]}"
    s.shutdown()


@pytest.fixture
def polite(tmp_path, monkeypatch, server):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    allow = tmp_path / "allowed.txt"
    allow.write_text(server + "\n")
    monkeypatch.setenv("OMR_ALLOWLIST", str(allow))
    monkeypatch.setenv("OMR_BACKOFF_BASE_S", "0.01")
    mails = tmp_path / "mails.log"
    stub = tmp_path / "notify.sh"
    stub.write_text(f'#!/bin/bash\necho "$@" >> {mails}\n')
    stub.chmod(0o755)
    monkeypatch.setenv("OMR_NOTIFY", str(stub))
    import ingest.polite as p
    p = importlib.reload(p)
    p._mails = mails
    return p


def test_429_backs_off_trips_and_stops(polite, server):
    c = polite.Polite(min_interval_s=0)
    with pytest.raises(polite.HostTripped):
        c.get(f"http://{server}/limited")
    limited = [t for path, t in HITS if path == "/limited"]
    assert len(limited) == polite.TRIP_AFTER
    gaps = [b - a for a, b in zip(limited, limited[1:])]
    assert gaps[-1] > gaps[0] * 3  # exponential, not a tight retry
    n = len(HITS)
    with pytest.raises(polite.HostTripped):  # stays stopped, even for good URLs, even in a new client
        polite.Polite(min_interval_s=0).get(f"http://{server}/fine")
    assert len(HITS) == n
    assert len(polite._mails.read_text().splitlines()) == 1


def test_unlisted_host_refused(polite):
    with pytest.raises(polite.Refused, match="allowlist"):
        polite.Polite().get("http://example.org/score.jpg")
    assert HITS == []


def test_robots_disallow_respected(polite, server):
    c = polite.Polite(min_interval_s=0)
    with pytest.raises(polite.Refused, match="robots"):
        c.get(f"http://{server}/private/x.jpg")
    assert c.get(f"http://{server}/public/x.jpg").status_code == 200
    assert c.state(server)["robots_path"] == "robots fetched"


def test_unreachable_robots_means_proceed(polite, tmp_path, monkeypatch):
    dead = "127.0.0.1:9"  # discard port: connection refused
    (tmp_path / "allowed.txt").write_text(dead + "\n")
    c = polite.Polite(min_interval_s=0, timeout_s=2)
    assert c._robots_allows(f"http://{dead}/x", dead, "http")
    assert c.state(dead)["robots_path"] == "robots unreachable, assumed open"


def test_interval_holds_across_clients(polite, server):
    a, b = polite.Polite(min_interval_s=0.3), polite.Polite(min_interval_s=0.3)
    for c in (a, b, a, b):
        c.get(f"http://{server}/fine")
    times = [t for path, t in HITS if path == "/fine"]
    assert min(y - x for x, y in zip(times, times[1:])) >= 0.28
