"""ops/probe.py is the only web access for search workers (issue #8): it must go through polite.py, so a
robots-disallowed URL is never requested, exits 3 and is logged as refused, and an allowed one is fetched only
after robots.txt was read."""
import json
import os
import subprocess
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

PROBE = Path(__file__).resolve().parent.parent / "ops" / "probe.py"
HITS = []


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append(self.path)
        body = b"User-agent: *\nDisallow: /private\n" if self.path == "/robots.txt" else b"ok"
        self.send_response(200)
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


def probe(url, data):
    env = {**os.environ, "OMR_DATA": str(data), "OMR_NOTIFY": "/bin/true"}
    return subprocess.run([sys.executable, str(PROBE), url, "--max-bytes", "0"], env=env, capture_output=True, text=True)


def logged(data):
    return [json.loads(l) for l in (data / "polite" / "probe_log.jsonl").read_text().splitlines()]


def test_disallowed_url_is_refused_logged_and_never_requested(server, tmp_path):
    r = probe(f"http://{server}/private/x", tmp_path)
    assert r.returncode == 3, r.stderr
    assert "/private/x" not in HITS and HITS == ["/robots.txt"]
    (row,) = logged(tmp_path)
    assert row["url"].endswith("/private/x") and "refused" in row


def test_allowed_url_is_fetched_after_robots_and_logged(server, tmp_path):
    r = probe(f"http://{server}/fine", tmp_path)
    assert r.returncode == 0, r.stderr
    assert HITS == ["/robots.txt", "/fine"]
    (row,) = logged(tmp_path)
    assert row["status"] == 200 and row["robots_path"]
