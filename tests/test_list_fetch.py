"""list_fetch: files sized from Content-Length, and files a server renders on the fly (no Content-Length) that the
list caps with max_bytes. Fake local server, no real network."""
import json

import pytest

from test_archive_fetch import env, ledger_rows, raw_entries  # noqa: F401  (env is a fixture)


def unsized(body):
    """A handler that sends the body with no Content-Length, as an IIIF image server does."""
    def h(req):
        req.send_response(200)
        req.send_header("Content-Type", "application/octet-stream")
        req.end_headers()
        req.wfile.write(body)
        req.close_connection = True
    return h


def plan_and_fetch(srv, tmp_path, entries):
    import ingest.list_fetch as lf
    lst = tmp_path / "list.json"
    lst.write_text(json.dumps(entries))
    plan = lf.list_plan(srv.host, "pages", lst, srv.client)
    return plan, srv.am.fetch_files(plan, srv.client)


def test_unsized_file_without_a_cap_is_refused(env, tmp_path):
    env.handlers["/p1.bin"] = unsized(b"x" * 300)
    with pytest.raises(RuntimeError, match="Content-Length None"):
        plan_and_fetch(env, tmp_path, [{"name": "p1.bin", "url": env.base + "/p1.bin"}])


def test_unsized_file_with_a_cap_downloads_and_records_its_real_size(env, tmp_path):
    env.handlers["/p1.bin"] = unsized(b"x" * 300)
    env.handlers["/p2.bin"] = unsized(b"y" * 700)
    plan, dest = plan_and_fetch(env, tmp_path, [{"name": f"p{i}.bin", "url": f"{env.base}/p{i}.bin", "max_bytes": 1000}
                                                for i in (1, 2)])
    assert env.reserved == [int(1.2 * 2000)]
    assert (dest / "p1.bin").stat().st_size == 300 and (dest / "p2.bin").stat().st_size == 700
    rows = ledger_rows(env, f"fetch-{env.host}-pages-{plan.rev}")
    assert sorted(r["bytes"] for r in rows.values()) == [300, 700]
    assert json.loads((dest / ".fetch.json").read_text())["bytes"] == 1000


def test_unsized_file_past_its_cap_stops_and_nothing_is_renamed(env, tmp_path):
    env.handlers["/p1.bin"] = unsized(b"x" * 1500)
    with pytest.raises(RuntimeError, match="more than the advertised 1000 bytes"):
        plan_and_fetch(env, tmp_path, [{"name": "p1.bin", "url": env.base + "/p1.bin", "max_bytes": 1000}])
    assert raw_entries(env) == []
