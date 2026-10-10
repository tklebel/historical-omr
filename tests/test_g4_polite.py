"""G4 proofs: 429 backs off then trips and stops; unlisted host refused; robots disallow respected;
unreachable robots means proceed; the per-host interval holds."""
import importlib
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

HITS = []
UAS = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append((self.path, time.time()))
        UAS.append(self.headers.get("User-Agent"))
        extra = {}
        if len([1 for p, _ in HITS if p == self.path]) > 12 and self.path != "/robots.txt":
            body, code = b"runaway client", 200  # a client that never stops retrying fails by assertion, not by timeout
        elif self.path == "/robots.txt" and getattr(Handler, "robots_redirect", False):
            body, code, extra = b"", 302, {"Location": "/robots-real.txt"}
        elif self.path == "/robots-real.txt":
            body, code = b"User-agent: *\nDisallow: /\n", 200
        elif self.path == "/robots.txt":
            body, code = getattr(Handler, "robots", b"User-agent: *\nDisallow: /private\n"), 200
        elif self.path == "/ra":  # 429 with Retry-After on the first hit only
            first = len([1 for p, _ in HITS if p == "/ra"]) == 1
            body, code, extra = (b"wait", 429, {"Retry-After": "7"}) if first else (b"ok", 200, {})
        elif self.path.startswith("/limited"):
            body, code = b"slow down", 429
        elif self.path.startswith("/flaky"):  # per path: 403 on the first hit, 200 on the second
            odd = len([1 for q, _ in HITS if q == self.path]) == 1
            body, code = (b"no", 403) if odd else (b"ok", 200)
        elif self.path == "/forbidden":
            body, code = b"no", 403
        elif self.path == "/unavailable":
            body, code = b"later", 503
        elif self.path == "/slowdown":
            body, code, extra = b"wait", 429, {"Retry-After": str(10**9)}
        elif self.path == "/to-unlisted":  # same server, but under a hostname that is not on the allowlist
            body, code, extra = b"", 302, {"Location": f"http://localhost:{self.server.server_address[1]}/landed"}
        elif self.path == "/to-private":
            body, code, extra = b"", 302, {"Location": "/private/x"}
        elif self.path == "/to-fine":
            body, code, extra = b"", 301, {"Location": "/fine"}
        elif self.path == "/loop":
            body, code, extra = b"", 302, {"Location": "/loop"}
        else:
            body, code = b"ok", 200
        self.send_response(code)
        for k, v in extra.items():
            self.send_header(k, v)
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
    UAS.clear()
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
    assert len([1 for path, _ in HITS if path == "/limited"]) == polite.TRIP_AFTER
    n = len(HITS)
    with pytest.raises(polite.HostTripped):  # stays stopped, even for good URLs, even in a new client
        polite.Polite(min_interval_s=0).get(f"http://{server}/fine")
    assert len(HITS) == n
    assert len(polite._mails.read_text().splitlines()) == 1
    assert polite._mails.read_text().startswith("beat ")   # logged for the tick, never emailed to Ruggero


def test_backoff_waits_double_each_time(polite, server, monkeypatch):
    sleeps = []
    monkeypatch.setattr(polite.time, "sleep", sleeps.append)
    with pytest.raises(polite.HostTripped):
        polite.Polite(min_interval_s=0).get(f"http://{server}/limited")
    waits = [s for s in sleeps if s > 0]  # computed values, not wall-clock; interval 0 adds no rate-limit sleeps
    assert waits == pytest.approx([0.01 * 2 ** i for i in range(polite.TRIP_AFTER - 1)])


def test_scattered_blocks_do_not_trip(polite, server):
    c = polite.Polite(min_interval_s=0)
    for i in range(polite.TRIP_AFTER + 2):  # each get = one 403 then a 200: 7 blocks in total, never 2 in a row
        assert c.get(f"http://{server}/flaky{i}").text == "ok"
    assert not c.state(server)["tripped"] and c.state(server)["consecutive_blocks"] == 0


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://{server}/x", "gopher://{server}/x"])
def test_non_http_schemes_refused(polite, server, url):
    with pytest.raises(polite.Refused, match="scheme"):
        polite.Polite(min_interval_s=0).get(url.format(server=server))
    assert HITS == []


def test_interval_holds_across_threads(polite, server):
    c = polite.Polite(min_interval_s=0.3)
    ts = [threading.Thread(target=c.get, args=(f"http://{server}/fine",)) for _ in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    times = sorted(t for _, t in HITS)  # server-side, robots.txt included
    assert len(times) >= 5
    assert min(y - x for x, y in zip(times, times[1:])) >= 0.25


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


@pytest.mark.parametrize("path", ["forbidden", "unavailable"])
def test_403_and_503_also_trip(polite, server, path):
    with pytest.raises(polite.HostTripped):
        polite.Polite(min_interval_s=0).get(f"http://{server}/{path}")
    assert len([1 for p, _ in HITS if p == "/" + path]) == polite.TRIP_AFTER


def test_user_agent_sent_on_page_and_robots(polite, server):
    polite.Polite(min_interval_s=0).get(f"http://{server}/fine")
    assert len(UAS) == 2 and set(UAS) == {polite.USER_AGENT}  # robots.txt and the page
    assert "@" not in polite.USER_AGENT


def test_backoff_never_exceeds_cap(polite, server, monkeypatch):
    sleeps = []
    monkeypatch.setattr(polite, "BACKOFF_CAP_S", 0.5)
    monkeypatch.setattr(polite.time, "sleep", sleeps.append)
    with pytest.raises(polite.HostTripped):
        polite.Polite(min_interval_s=0).get(f"http://{server}/slowdown")  # Retry-After: 10**9
    assert len(sleeps) == polite.TRIP_AFTER - 1 and max(sleeps) <= 0.5


def test_redirect_to_unlisted_host_refused(polite, server):
    with pytest.raises(polite.Refused, match="allowlist"):
        polite.Polite(min_interval_s=0).get(f"http://{server}/to-unlisted")
    assert "/landed" not in [p for p, _ in HITS]  # never requested


def test_redirect_into_robots_disallowed_path_refused(polite, server):
    with pytest.raises(polite.Refused, match="robots"):
        polite.Polite(min_interval_s=0).get(f"http://{server}/to-private")
    assert "/private/x" not in [p for p, _ in HITS]


def test_redirect_to_listed_host_followed_manually(polite, server):
    assert polite.Polite(min_interval_s=0).get(f"http://{server}/to-fine").text == "ok"


def test_redirect_loop_stops_after_max_hops(polite, server):
    with pytest.raises(polite.Refused, match="redirects"):
        polite.Polite(min_interval_s=0).get(f"http://{server}/loop")
    assert len([1 for p, _ in HITS if p == "/loop"]) == polite.MAX_HOPS + 1


def test_block_counter_survives_concurrent_updates(polite, server, monkeypatch):
    c = polite.Polite(min_interval_s=0)
    real_save = polite.Polite._save_state

    def slow_save(self, host, st):
        time.sleep(0.01)  # widen the read-modify-write window
        real_save(self, host, st)
    monkeypatch.setattr(polite.Polite, "_save_state", slow_save)
    ts = [threading.Thread(target=c._count_block, args=(server,)) for _ in range(12)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert c.state(server)["consecutive_blocks"] == 12


def test_robots_crawl_delay_raises_interval(polite, server, monkeypatch):
    monkeypatch.setattr(Handler, "robots", b"User-agent: *\nCrawl-delay: 1\n", raising=False)
    c = polite.Polite(min_interval_s=0)
    c.get(f"http://{server}/fine")
    c.get(f"http://{server}/fine")
    times = [t for path, t in HITS if path == "/fine"]
    assert times[1] - times[0] >= 0.95


def test_retry_after_is_honoured(polite, server, monkeypatch):
    sleeps = []
    monkeypatch.setattr(polite.time, "sleep", sleeps.append)
    assert polite.Polite(min_interval_s=0).get(f"http://{server}/ra").text == "ok"
    assert max(sleeps) >= 7  # backoff base is 0.01 s here: only Retry-After can produce 7


def test_robots_redirect_is_not_followed(polite, server, monkeypatch):
    monkeypatch.setattr(Handler, "robots_redirect", True, raising=False)
    assert polite.Polite(min_interval_s=0).get(f"http://{server}/fine").text == "ok"  # redirect = unreachable = proceed
    assert "/robots-real.txt" not in [p for p, _ in HITS]


CHILD = '''
import sys, time
sys.path.insert(0, sys.argv[1])
import ingest.polite as p
c = p.Polite(min_interval_s=0.2)
while time.time() < float(sys.argv[3]):
    time.sleep(0.005)
for _ in range(3):
    c.get(f"http://{sys.argv[2]}/fine")
'''


def test_interval_holds_across_processes(polite, server, tmp_path):
    import os, subprocess, sys
    from pathlib import Path
    root = str(Path(polite.__file__).parent.parent)
    start = time.time() + 4
    procs = [subprocess.Popen([sys.executable, "-c", CHILD, root, server, str(start)], env=os.environ.copy())
             for _ in range(5)]
    assert all(p.wait() == 0 for p in procs)
    times = sorted(t for _, t in HITS)  # server-side timestamps, robots.txt included
    assert len(times) >= 15
    assert min(y - x for x, y in zip(times, times[1:])) >= 0.15
