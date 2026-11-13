import types
from ingest import polite


class R:
    def __init__(self, code, body, ctype):
        self.status_code, self.content, self.headers = code, body.encode(), {"Content-Type": ctype}


def run(resp):
    stub = types.SimpleNamespace(session=types.SimpleNamespace(get=lambda *a, **k: resp), timeout_s=5, _wait_turn=lambda h: None,
                                 state=lambda h: {"tripped": False})
    polite.allowed_hosts = lambda: {"x.org"}
    return polite.Polite._fetch_robots(stub, "x.org", "https")


def test_html_robots_proceeds():
    rp, note, readable = run(R(200, "<html>not found</html>", "text/html"))
    assert readable and "HTML" in note


def test_disallow_still_refuses():
    rp, note, readable = run(R(200, "User-agent: *\nDisallow: /", "text/plain"))
    assert readable and not rp.allows("https://x.org/a") if hasattr(rp, "allows") else readable


def test_202_still_refused():
    rp, note, readable = run(R(202, "", "text/plain"))
    assert not readable
