"""G3 discovery: RISM paging + record fetch + host grouping, against a local fake server of recorded shape."""
import importlib
import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import pytest

SEEN = []
SOURCES = {  # id -> record (JSON-LD shape: links nested under digitization-like keys)
    1: {"id": "S/1", "digitizations": [{"url": "https://imslp.org/a.pdf"}, {"url": "https://digital.bib-bvb.de/x1"}]},
    2: {"id": "S/2", "external-resources": [{"url": "https://digital.bib-bvb.de/x2"}], "site": "https://rism.online/x"},
    3: {"id": "S/3", "digitizations": [{"url": "https://digital.bib-bvb.de/x1"}], "note": "https://notalink.example/"},
    4: {"id": "S/4"},
}


class H(BaseHTTPRequestHandler):
    ROBOTS = b"User-agent: *\nAllow: /\n"

    def do_GET(self):
        SEEN.append((self.path, self.headers.get("Accept")))
        host = self.headers["Host"]
        if self.path == "/robots.txt":
            body = self.ROBOTS
        elif self.path.startswith("/search") and "page=2" not in self.path:
            body = json.dumps({"items": [{"id": f"http://{host}/sources/1"}, {"id": f"http://{host}/sources/2"}],
                               "view": {"next": f"http://{host}/search?mode=sources&q=Vivaldi&page=2"}}).encode()
        elif self.path.startswith("/search"):
            body = json.dumps({"items": [{"id": f"http://{host}/sources/3"}, {"id": f"http://{host}/sources/4"}],
                               "view": {}}).encode()
        else:
            body = json.dumps(SOURCES[int(self.path.rsplit("/", 1)[1])]).encode()
        self.send_response(200)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *a):
        pass


@pytest.fixture
def env(tmp_path, monkeypatch):
    s = ThreadingHTTPServer(("127.0.0.1", 0), H)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    host = f"127.0.0.1:{s.server_address[1]}"
    SEEN.clear()
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    (tmp_path / "allowed.txt").write_text(host + "\n")
    monkeypatch.setenv("OMR_ALLOWLIST", str(tmp_path / "allowed.txt"))
    monkeypatch.setenv("OMR_RISM_BASE", f"http://{host}")
    import ingest.polite as p
    import ingest.discover_rism as d
    importlib.reload(p)
    d = importlib.reload(d)
    yield d, p
    s.shutdown()


def test_groups_links_by_host_across_pages(env):
    d, p = env
    rows, counts = d.discover(p.Polite(min_interval_s=0), "Vivaldi")
    assert counts == {"sources": 4, "sources_with_external_links": 3, "hosts": 2}
    bvb = rows[0]  # most links first
    assert bvb["host"] == "digital.bib-bvb.de" and bvb["count"] == 2 and bvb["composers"] == ["Vivaldi"]
    assert bvb["examples"] == ["https://digital.bib-bvb.de/x1", "https://digital.bib-bvb.de/x2"]
    assert rows[1]["host"] == "imslp.org" and rows[1]["count"] == 1  # rism's own host and non-link strings dropped


def test_requests_use_ld_json_and_query_shape(env):
    d, p = env
    d.discover(p.Polite(min_interval_s=0), "Vivaldi", max_pages=1)
    search = SEEN[1]  # SEEN[0] is robots.txt
    assert "mode=sources" in search[0] and "q=Vivaldi" in search[0] and "rows=100" in search[0]
    assert "fq=has-digitization:true" in search[0]
    assert all(a == "application/ld+json" for path, a in SEEN if path != "/robots.txt")
    assert not any("page=2" in path for path, _ in SEEN)  # max_pages respected


def test_writes_jsonl_atomically(env, tmp_path):
    d, p = env
    rows, _ = d.discover(p.Polite(min_interval_s=0), "Vivaldi")
    out = tmp_path / "disc" / "v.jsonl"
    d.write_jsonl(rows, out)
    back = [json.loads(l) for l in out.read_text().splitlines()]
    assert back == rows and not list(out.parent.glob(".*.tmp"))


def test_robots_refusal_stops_the_run(env, monkeypatch):
    d, p = env
    monkeypatch.setattr(H, "ROBOTS", b"User-agent: *\nDisallow: /search\n")
    with pytest.raises(p.Refused, match="robots"):
        d.discover(p.Polite(min_interval_s=0), "Vivaldi")
    assert [path for path, _ in SEEN] == ["/robots.txt"]  # nothing under /search was requested
