"""G4 proofs: 429 backs off then trips and stops; unlisted host refused; robots disallow respected;
unreachable robots means proceed; the per-host interval holds."""
import importlib
import json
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
            body, code, extra = b"", 302, {"Location": getattr(Handler, "robots_redirect_to", "/robots-real.txt")}
        elif self.path == "/robots.txt" and getattr(Handler, "robots_status", None):
            body, code = b"robots status", Handler.robots_status
        elif self.path == "/robots.txt" and getattr(Handler, "robots_html", False):
            body, code, extra = b"<html>login</html>", 200, {"Content-Type": "text/html"}
        elif self.path == "/robots.txt" and getattr(Handler, "robots_named", False):
            body, code = b"User-agent: historical-omr\nDisallow: /\n\nUser-agent: *\nAllow: /\n", 200
        elif self.path == "/login.html":
            body, code, extra = b"<html>please log in</html>", 200, {"Content-Type": "text/html"}
        elif self.path == "/robots-real.txt":
            body, code = b"User-agent: *\nDisallow: /\n", 200
        elif self.path == "/robots.txt":
            body, code = getattr(Handler, "robots", b"User-agent: *\nDisallow: /private\n"), 200
            if getattr(Handler, "robots_ct", None):
                extra = {"Content-Type": Handler.robots_ct}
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
    # interval is 0.3 s; server-side timestamps jitter by tens of ms on a busy runner (0.2386 seen), a missing interval gives about 0
    assert min(y - x for x, y in zip(times, times[1:])) >= 0.2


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


def test_robots_redirect_is_followed_and_its_rules_apply(polite, server, monkeypatch):
    monkeypatch.setattr(Handler, "robots_redirect", True, raising=False)  # -> /robots-real.txt: Disallow: /
    with pytest.raises(polite.Refused, match="robots"):
        polite.Polite(min_interval_s=0).get(f"http://{server}/fine")
    assert "/robots-real.txt" in [p for p, _ in HITS] and "/fine" not in [p for p, _ in HITS]


def test_robots_redirect_to_a_page_means_no_rules_and_proceeds(polite, server, monkeypatch):
    # manager ruling 2026-11-08: robots.txt that ends on an HTML page (soft 404) is unavailable = proceed
    monkeypatch.setattr(Handler, "robots_redirect", True, raising=False)
    monkeypatch.setattr(Handler, "robots_redirect_to", "/login.html", raising=False)
    c = polite.Polite(min_interval_s=0)
    c.get(f"http://{server}/fine")
    assert "/fine" in [p for p, _ in HITS]
    assert c.state(server)["robots_path"].startswith("robots absent")


def test_robots_redirect_to_unlisted_host_is_unreadable_and_not_contacted(polite, server, monkeypatch):
    port = server.split(":")[1]
    monkeypatch.setattr(Handler, "robots_redirect", True, raising=False)
    monkeypatch.setattr(Handler, "robots_redirect_to", f"http://localhost:{port}/robots-real.txt", raising=False)
    with pytest.raises(polite.Refused, match="cannot read"):
        polite.Polite(min_interval_s=0).get(f"http://{server}/fine")
    assert [p for p, _ in HITS] == ["/robots.txt"]


def test_robots_html_page_means_no_rules_and_proceeds(polite, server, monkeypatch):
    monkeypatch.setattr(Handler, "robots_html", True, raising=False)
    polite.Polite(min_interval_s=0).get(f"http://{server}/fine")
    assert "/fine" in [p for p, _ in HITS]


@pytest.mark.parametrize("status", [429])
def test_robots_429_is_unreadable_and_refused(polite, server, monkeypatch, status):
    monkeypatch.setattr(Handler, "robots_status", status, raising=False)
    c = polite.Polite(min_interval_s=0)
    with pytest.raises(polite.Refused, match="cannot read"):
        c.get(f"http://{server}/fine")
    assert "/fine" not in [p for p, _ in HITS]
    assert str(status) in c.state(server)["robots_path"]


@pytest.mark.parametrize("status,allowed", [(401, True), (403, True), (404, True), (410, True), (500, True), (503, True)])
def test_robots_absent_or_5xx_means_proceed(polite, server, monkeypatch, status, allowed):
    monkeypatch.setattr(Handler, "robots_status", status, raising=False)
    assert polite.Polite(min_interval_s=0).get(f"http://{server}/private/x").text == "ok"


def test_robots_rules_naming_our_agent_are_applied(polite, server, monkeypatch):
    monkeypatch.setattr(Handler, "robots_named", True, raising=False)  # our name: Disallow /, everyone else: Allow /
    with pytest.raises(polite.Refused, match="robots"):
        polite.Polite(min_interval_s=0).get(f"http://{server}/fine")


@pytest.mark.parametrize("ct", ["text/plain", "text/plain; charset=utf-8"])
def test_robots_with_utf8_bom_is_still_applied(polite, server, monkeypatch, ct):
    monkeypatch.setattr(Handler, "robots", b"\xef\xbb\xbfUser-agent: *\nDisallow: /private\n", raising=False)
    monkeypatch.setattr(Handler, "robots_ct", ct, raising=False)
    c = polite.Polite(min_interval_s=0)
    with pytest.raises(polite.Refused, match="robots"):
        c.get(f"http://{server}/private/x")
    assert c.get(f"http://{server}/fine").text == "ok"


def test_crawl_delay_for_our_agent_beats_the_star_delay(polite, server, monkeypatch):
    monkeypatch.setattr(Handler, "robots", b"User-agent: historical-omr\nCrawl-delay: 1\n\nUser-agent: *\nCrawl-delay: 0\n", raising=False)
    c = polite.Polite(min_interval_s=0)
    c.get(f"http://{server}/fine")
    c.get(f"http://{server}/fine")
    times = [t for path, t in HITS if path == "/fine"]
    assert times[1] - times[0] >= 0.95


def test_robots_fetched_once_per_host_across_threads_and_instances(polite, server):
    clients = [polite.Polite(min_interval_s=0) for _ in range(3)]
    ths = [threading.Thread(target=c.get, args=(f"http://{server}/p{i}",)) for i, c in enumerate(clients) for _ in range(2)]
    [t.start() for t in ths]
    [t.join() for t in ths]
    assert [p for p, _ in HITS].count("/robots.txt") == 1


def test_assumed_open_is_retried_after_its_short_lifetime(polite, server, monkeypatch):
    monkeypatch.setattr(Handler, "robots_status", 500, raising=False)
    monkeypatch.setattr(polite, "ROBOTS_RETRY_S", 0)
    c = polite.Polite(min_interval_s=0)
    assert c.get(f"http://{server}/private/x").text == "ok"  # robots 5xx: assumed open
    monkeypatch.setattr(Handler, "robots_status", None)
    with pytest.raises(polite.Refused, match="robots"):  # the retry reads the real rules
        c.get(f"http://{server}/private/x")


def test_rules_read_are_kept_for_the_long_lifetime(polite, server, monkeypatch):
    monkeypatch.setattr(polite, "ROBOTS_RETRY_S", 0)  # must not apply to successfully read rules
    c = polite.Polite(min_interval_s=0)
    c.get(f"http://{server}/a")
    c.get(f"http://{server}/b")
    assert [p for p, _ in HITS].count("/robots.txt") == 1


def test_rules_read_expire_after_the_long_lifetime(polite, server, monkeypatch):
    monkeypatch.setattr(polite, "ROBOTS_TTL_S", 0)
    c = polite.Polite(min_interval_s=0)
    c.get(f"http://{server}/a")
    c.get(f"http://{server}/b")
    assert [p for p, _ in HITS].count("/robots.txt") == 2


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


# -- RFC 9309 matching: wildcards, end anchor, longest match, group selection, encoding ------------------------------

def _rules(polite, server, monkeypatch, robots: bytes):
    monkeypatch.setattr(Handler, "robots", robots, raising=False)
    c = polite.Polite(min_interval_s=0)

    def allowed(path):
        try:
            c.get(f"http://{server}{path}")
            return True
        except polite.Refused as e:
            assert "robots" in str(e)
            return False
    return allowed


@pytest.mark.parametrize("path,ok", [("/a/b/tree/x", False), ("/a/b/trees/x", True), ("/tree/x", True)])
def test_star_wildcard_in_the_middle(polite, server, monkeypatch, path, ok):
    assert _rules(polite, server, monkeypatch, b"User-agent: *\nDisallow: /*/tree/\n")(path) is ok


@pytest.mark.parametrize("path,ok", [("/x/y.pdf", False), ("/x/y.pdf?z=1", True), ("/x/y.pdfx", True)])
def test_dollar_anchors_the_end(polite, server, monkeypatch, path, ok):
    assert _rules(polite, server, monkeypatch, b"User-agent: *\nDisallow: /*.pdf$\n")(path) is ok


def test_query_string_is_part_of_the_matched_path(polite, server, monkeypatch):
    allowed = _rules(polite, server, monkeypatch, b"User-agent: *\nDisallow: /*?action=\n")
    assert allowed("/w?action=edit") is False
    assert allowed("/w?other=1") is True
    assert allowed("/w") is True


def test_longest_match_beats_a_shorter_allow(polite, server, monkeypatch):
    allowed = _rules(polite, server, monkeypatch, b"User-agent: *\nAllow: /\nDisallow: /p\n")
    assert allowed("/p/1") is False
    assert allowed("/q") is True


def test_longest_match_beats_a_shorter_disallow(polite, server, monkeypatch):
    allowed = _rules(polite, server, monkeypatch, b"User-agent: *\nDisallow: /p\nAllow: /p/ok\n")
    assert allowed("/p/ok") is True
    assert allowed("/p/no") is False


def test_equal_length_allow_beats_disallow(polite, server, monkeypatch):
    assert _rules(polite, server, monkeypatch, b"User-agent: *\nDisallow: /p\nAllow: /p\n")("/p/1") is True


def test_group_naming_our_agent_replaces_the_star_group_case_insensitively(polite, server, monkeypatch):
    allowed = _rules(polite, server, monkeypatch,
                     b"User-agent: *\nDisallow: /\n\nUser-agent: Historical-OMR\nDisallow: /secret\n")
    assert allowed("/fine") is True
    assert allowed("/secret/x") is False


def test_other_agents_group_is_not_ours(polite, server, monkeypatch):
    allowed = _rules(polite, server, monkeypatch, b"User-agent: googlebot\nDisallow: /\n")
    assert allowed("/fine") is True


def test_several_user_agent_lines_share_one_group(polite, server, monkeypatch):
    allowed = _rules(polite, server, monkeypatch, b"User-agent: historical-omr\nUser-agent: bingbot\nDisallow: /x\n")
    assert allowed("/x/1") is False


@pytest.mark.parametrize("rule,path,ok", [("/a b", "/a%20b", False), ("/a%20b", "/a b", False),
                                          ("/%7Euser", "/~user/x", False), ("/~user", "/%7euser/x", False),
                                          ("/a%2Fb", "/a/b", False)])
def test_percent_encoding_equivalence(polite, server, monkeypatch, rule, path, ok):
    # unreserved characters and spaces compare equal encoded or not. RFC 9309 keeps %2F distinct from "/", but a
    # disallow rule is also read decoded (servers often treat them alike), so in doubt we refuse
    allowed = _rules(polite, server, monkeypatch, f"User-agent: *\nDisallow: {rule}\n".encode())
    assert allowed(path) is ok


@pytest.mark.parametrize("rule,path", [("/wiki/Special:", "/wiki/Special%3ASearch"), ("/wiki/Special:", "/wiki/Special%3aSearch"),
                                       ("/search?", "/search%3Fq=1"), ("/a/b", "/a%2Fb"),
                                       ("/wiki/Special%3A", "/wiki/Special:Search"), ("/wiki/Special%3a", "/wiki/Special:Search")])
def test_encoded_reserved_character_does_not_slip_past_a_rule(polite, server, monkeypatch, rule, path):
    # MediaWiki (imslp, cpdl) serves /wiki/Special%3ASearch as /wiki/Special:Search: the decoded form must be checked too
    allowed = _rules(polite, server, monkeypatch, f"User-agent: *\nDisallow: {rule}\n".encode())
    assert allowed(path) is False


@pytest.mark.parametrize("rule,path", [("/%7Eme", "/~me/a"), ("/~me", "/%7Eme/a"), ("/%7eme", "/~me/a")])
def test_encoded_unreserved_allow_rule_still_allows(polite, server, monkeypatch, rule, path):
    # an Allow written with %7E must still open "~" paths under a blanket Disallow, or we refuse pages we may read
    allowed = _rules(polite, server, monkeypatch, f"User-agent: *\nAllow: {rule}\nDisallow: /\n".encode())
    assert allowed(path) is True


def test_empty_disallow_allows_everything(polite, server, monkeypatch):
    assert _rules(polite, server, monkeypatch, b"User-agent: *\nDisallow:\n")("/anything?x=1") is True


def test_rule_without_leading_slash_or_wildcard_is_prefix_only(polite, server, monkeypatch):
    allowed = _rules(polite, server, monkeypatch, b"User-agent: *\nDisallow: /fish\n")
    assert allowed("/fish.html") is False
    assert allowed("/Fish") is True  # paths are case sensitive


# -- adaptive rate (Ruggero, 2026-10-19) ---------------------------------------------------------
@pytest.fixture
def big(polite, server, tmp_path, monkeypatch):
    f = tmp_path / "big.txt"
    f.write_text(server + "  # test\n")
    monkeypatch.setattr(polite, "BIG_HOSTS", f)
    monkeypatch.setattr(polite, "RAMP_EVERY_S", 0)
    return polite.Polite(min_interval_s=1.0)


def _feed(c, host, n, status=200, seconds=0.1):
    for _ in range(n):
        c._adapt_rate(host, status, seconds)


def test_big_host_ramps_one_per_step_up_to_the_cap(big, server):
    _feed(big, server, 20)  # window full: start latency recorded, rate still the fleet start of 5 (2026-11-14)
    assert big.state(server).get("rate", 5.0) == 5.0
    _feed(big, server, 2)
    assert big.state(server)["rate"] == 7
    _feed(big, server, 30)
    assert big.state(server)["rate"] == 8  # capped


def test_small_host_never_ramps(polite, server):
    c = polite.Polite(min_interval_s=1.0)  # not on the big-host list
    _feed(c, server, 60)
    assert c.state(server).get("rate", 1.0) == 1.0


def test_429_halves_and_holds_30_minutes(big, server):
    _feed(big, server, 20 + 7)
    assert big.state(server)["rate"] == 8
    big._adapt_rate(server, 429, 0.1)
    st = big.state(server)
    assert st["rate"] == 4 and st["hold_until"] > time.time() + 1700
    _feed(big, server, 10)
    assert big.state(server)["rate"] == 4  # held, no ramp
    assert "answer 429" in (big.dir / f"{server.replace(':', '_')}.rate.log").read_text()


def test_latency_doubling_halves(big, server):
    _feed(big, server, 20 + 2)
    assert big.state(server)["rate"] == 7
    _feed(big, server, 20, seconds=0.25)  # median 2.5x the start
    assert big.state(server)["rate"] < 7


def test_interval_follows_the_rate(big, server, monkeypatch):
    _feed(big, server, 20 + 3)  # rate 8
    sleeps = []
    import ingest.polite as p
    monkeypatch.setattr(p.time, "sleep", sleeps.append)
    p_ = p.Polite(min_interval_s=1.0)
    p_._wait_turn(server)
    p_._wait_turn(server)
    assert 0 < sleeps[-1] <= 0.125


def test_429_at_rate_one_still_holds_the_ramp(big, server):
    _feed(big, server, 20)
    big._adapt_rate(server, 429, 0.1)
    _feed(big, server, 10)
    assert big.state(server).get("rate", 5.0) == 2.5  # halved from the start of 5, and the ramp is held


def test_429_halves_a_rate_below_one_down_to_the_floor_and_never_raises_it(polite, server):
    c = polite.Polite(min_interval_s=1.0)
    st = c.state(server)
    c._set_rate(server, st, 0.5, "agreed slower rate")
    c._save_state(server, st)
    seen = []
    for _ in range(5):
        c._adapt_rate(server, 429, 0.1)
        seen.append(c.state(server)["rate"])
        st = c.state(server); st["rate_changed_at"] -= 60; c._save_state(server, st)   # a new burst, not requests in flight
    assert seen == [0.25, 0.125, 0.1, 0.1, 0.1]


def test_big_host_restarts_itself_after_cooloff_small_host_does_not(polite, server, monkeypatch, tmp_path):
    big = tmp_path / "big.txt"
    big.write_text(server + "\n")
    caps = tmp_path / "caps.tsv"
    caps.write_text(f"{server}\t0.4\n")
    monkeypatch.setenv("OMR_BIG_HOSTS", str(big))
    monkeypatch.setenv("OMR_HOST_CAPS", str(caps))
    monkeypatch.setenv("OMR_COOLOFF_S", "1")
    import importlib
    polite = importlib.reload(importlib.import_module("ingest.polite"))
    c = polite.Polite(min_interval_s=0)
    with pytest.raises(polite.HostTripped):                  # staged 403s: tripped
        c.get(f"http://{server}/forbidden")
    st = c.state(server)
    assert st["tripped"] and st["cycle"] == 1
    n = len(HITS)
    with pytest.raises(polite.HostTripped):                  # inside the cool-off: still stopped, nothing sent
        polite.Polite(min_interval_s=0).get(f"http://{server}/fine")
    assert len(HITS) == n
    time.sleep(1.1)
    assert polite.Polite(min_interval_s=0).get(f"http://{server}/fine").text == "ok"   # cool-off over: resumes with no hand reset
    st = c.state(server)
    assert not st["tripped"] and st["rate"] == pytest.approx(0.1)   # a quarter of the 0.4 cap
    assert "auto-restart after cool-off, cycle 1" in (tmp_path / "polite" / f"{server.replace(':', '_')}.rate.log").read_text()
    # small host (not in big_hosts): stays tripped
    big.write_text("")
    with pytest.raises(polite.HostTripped):
        c.get(f"http://{server}/forbidden")
    time.sleep(1.1)
    with pytest.raises(polite.HostTripped):
        polite.Polite(min_interval_s=0).get(f"http://{server}/fine")


def test_every_block_answer_is_saved_in_full(polite, server):
    c = polite.Polite(min_interval_s=0)
    with pytest.raises(polite.HostTripped):
        c.get(f"http://{server}/forbidden", headers={"Range": "bytes=0-9"})
    lines = [json.loads(l) for l in (c.dir / f"{server.replace(':', '_')}.blocks.jsonl").read_text().splitlines()]
    assert len(lines) == polite.TRIP_AFTER and lines[0]["status"] == 403 and lines[0]["body300"] == "no" and lines[0]["range"] == "bytes=0-9"
    assert "Server" in lines[0]["headers"]


def test_503_slowdown_on_a_backpressure_host_retries_without_tripping_and_403_still_trips(polite, server, monkeypatch):
    monkeypatch.setattr(polite, "SLOWDOWN_HOSTS", {server})   # data.commoncrawl.org in production (Manager 2026-11-16, D-2026-11-15-k)
    sleeps = []
    monkeypatch.setattr(polite.time, "sleep", sleeps.append)
    c = polite.Polite(min_interval_s=0)
    for _ in range(2):   # 2 x 4 tries = 8 x 503 in a row: no trip, rate untouched
        with pytest.raises(polite.SlowDown):
            c.get(f"http://{server}/unavailable")
    st = c.state(server)
    assert not st["tripped"] and st["consecutive_blocks"] == 0 and "hold_until" not in st or st.get("hold_until", 0) == 0
    assert [s for s in sleeps if s >= 20] == [20, 60, 180] * 2
    assert len([1 for p, _ in HITS if p == "/unavailable"]) == 8
    assert len((c.dir / f"{server.replace(':', '_')}.blocks.jsonl").read_text().splitlines()) == 8   # every 503 logged
    with pytest.raises(polite.HostTripped):   # 403 trips as before
        c.get(f"http://{server}/forbidden")
