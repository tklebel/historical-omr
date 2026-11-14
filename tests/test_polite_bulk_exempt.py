"""T101: a documented bulk-data endpoint whose robots Disallow targets crawlers (data.commoncrawl.org) is used as documented
(Ruggero 2026-11-09 'Yes a'); only hosts in registry/robots_bulk_exempt.txt, the exemption is recorded as the robots path."""
import pytest

from test_g4_polite import polite, server, Handler  # noqa: F401  (fixtures)


def test_exempt_host_is_fetched_despite_a_robots_disallow(polite, server, monkeypatch, tmp_path):
    f = tmp_path / "exempt.txt"; f.write_text(server + "  # documented bulk endpoint\n")
    monkeypatch.setattr(polite, "BULK_EXEMPT", f)
    monkeypatch.setattr(Handler, "robots", b"User-agent: *\nDisallow: /\n", raising=False)
    c = polite.Polite(min_interval_s=0)
    assert c.get(f"http://{server}/fine").status_code == 200
    assert "bulk" in c.state(server)["robots_path"]


def test_other_hosts_still_obey_a_disallow(polite, server, monkeypatch, tmp_path):
    f = tmp_path / "exempt.txt"; f.write_text("example.org\n")
    monkeypatch.setattr(polite, "BULK_EXEMPT", f)
    monkeypatch.setattr(Handler, "robots", b"User-agent: *\nDisallow: /\n", raising=False)
    with pytest.raises(polite.Refused, match="robots"):
        polite.Polite(min_interval_s=0).get(f"http://{server}/fine")
