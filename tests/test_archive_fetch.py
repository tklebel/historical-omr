"""archive_fetch: zenodo / dspace / git downloads against a fake local HTTP server. No real network."""
import hashlib
import importlib
import json
import subprocess
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote, urlsplit

import pytest

ROBOTS = "User-agent: *\nDisallow: /private/\nDisallow: /blocked/\n"


class Server:
    def __init__(self):
        self.routes, self.requests, self.handlers, self.headers = {}, [], {}, []
        outer = self

        class H(BaseHTTPRequestHandler):
            def do_GET(self):
                path = unquote(urlsplit(self.path).path)
                outer.requests.append(path)
                outer.headers.append((path, dict(self.headers)))
                if path in outer.handlers:
                    return outer.handlers[path](self)
                if path == "/robots.txt":
                    status, body = 200, ROBOTS.encode()
                elif path in outer.routes:
                    status, body = 200, outer.routes[path]
                else:
                    status, body = 404, b"not found"
                if isinstance(body, (dict, list)):
                    body = json.dumps(body).encode()
                self.send_response(status)
                self.send_header("Content-Length", str(len(body)))
                self.send_header("Content-Type", "application/octet-stream" if path.endswith((".zip", ".bin", ".txt")) else "application/json")
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *a):
                pass

        self.httpd = ThreadingHTTPServer(("127.0.0.1", 0), H)
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}"
        self.host = f"127.0.0.1:{self.httpd.server_address[1]}"
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()

    def hits(self, path):
        return self.requests.count(path)


@pytest.fixture
def env(tmp_path, monkeypatch):
    srv = Server()
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    monkeypatch.setenv("OMR_BUDGET_BYTES", str(10**14))
    monkeypatch.setenv("OMR_FS_MIN_FREE", "0")
    (tmp_path / "allowed.txt").write_text(srv.host + "\n")
    monkeypatch.setenv("OMR_ALLOWLIST", str(tmp_path / "allowed.txt"))
    import ingest.store, ingest.budget, ingest.polite, ingest.repo_fetch, ingest.archive_fetch
    for m in (ingest.store, ingest.budget, ingest.polite, ingest.repo_fetch, ingest.archive_fetch):
        importlib.reload(m)
    am = ingest.archive_fetch
    monkeypatch.setattr(am.budget, "measured_usage", lambda root=None, force=False: 0)
    reserved = []
    real_reserve = am.budget.reserve
    monkeypatch.setattr(am.budget, "reserve", lambda owner, n, root=am.budget.PROJECT: (reserved.append(n), real_reserve(owner, n, root))[1])
    for name, base in (("ZENODO", srv.base), ("DSPACE_API", srv.base + "/api"), ("GITHUB_API", srv.base + "/ghapi"), ("GITHUB", srv.base)):
        monkeypatch.setattr(am, name, base)
    client = am.Polite(min_interval_s=0)
    srv.reserved, srv.am, srv.client, srv.data = reserved, am, client, tmp_path
    yield srv
    srv.httpd.shutdown()


def md5(b):
    return hashlib.md5(b).hexdigest()


def zenodo_record(srv, files, rid="7", checksums=None):
    """files: {name: bytes}; the listing advertises their real sizes unless checksums/sizes are overridden by the caller."""
    srv.routes[f"/records/{rid}/export/json"] = {
        "revision_id": 3, "access": {"files": "public"}, "metadata": {"title": "t"},
        "files": {"entries": {n: {"key": n, "size": len(b), "checksum": "md5:" + (checksums or {}).get(n, md5(b))}
                              for n, b in files.items()}}}
    for n, b in files.items():
        srv.routes[f"/records/{rid}/files/{n}"] = b


def ledger_rows(srv, stage):
    return srv.am.store.Ledger(stage).latest()


def raw_entries(srv):
    raw = srv.data / "raw" / srv.host
    return sorted(p.name for p in raw.iterdir()) if raw.exists() else []


FILES = {"a.bin": b"A" * 5000, "b.json": b'{"x": [1, 2, 3]}'}


def test_zenodo_reserves_exactly_the_advertised_size_and_downloads(env):
    zenodo_record(env, FILES)
    dest = env.am.fetch("zenodo", "7", client=env.client)
    assert env.reserved == [sum(len(b) for b in FILES.values())]
    assert dest.name == "7@r3" and dest.parent.name == env.host
    assert {p.name for p in dest.iterdir()} == {"a.bin", "b.json", ".fetch.json"}
    rows = ledger_rows(env, f"fetch-{env.host}-7-r3")
    assert {i: r["status"] for i, r in rows.items()} == {"a.bin": "done", "b.json": "done"}
    assert rows["a.bin"]["checksum"] == "md5:" + md5(FILES["a.bin"]) and rows["b.json"]["verified"] == "json"
    assert raw_entries(env) == ["7@r3"]            # no temp dir left behind
    assert env.hits("/api/pid/find") == 0 and "/records/7/export/json" in env.requests  # listing came from the allowed route


def test_rerun_on_a_finished_destination_does_nothing(env):
    zenodo_record(env, FILES)
    dest = env.am.fetch("zenodo", "7", client=env.client)
    before = dict(sorted((p.name, p.stat().st_mtime_ns) for p in dest.iterdir()))
    downloads = env.hits("/records/7/files/a.bin")
    ledger_before = (env.data / "ledger" / f"fetch-{env.host}-7-r3" / "w0.jsonl").read_text()
    assert env.am.fetch("zenodo", "7", client=env.client) == dest
    assert env.hits("/records/7/files/a.bin") == downloads                   # nothing downloaded again
    assert len(env.reserved) == 1                                            # nothing reserved again
    assert dict(sorted((p.name, p.stat().st_mtime_ns) for p in dest.iterdir())) == before
    assert (env.data / "ledger" / f"fetch-{env.host}-7-r3" / "w0.jsonl").read_text() == ledger_before


def test_unfinished_destination_is_not_overwritten(env):
    zenodo_record(env, FILES)
    (env.data / "raw" / env.host / "7@r3").mkdir(parents=True)
    with pytest.raises(RuntimeError, match="not overwriting"):
        env.am.fetch("zenodo", "7", client=env.client)
    assert env.reserved == [] and env.hits("/records/7/files/a.bin") == 0


def test_download_past_the_advertised_size_stops_and_leaves_no_partial(env):
    zenodo_record(env, {"a.bin": b"A" * 5000})
    env.routes["/records/7/files/a.bin"] = b"A" * 50_000        # the host sends 10x what it advertised
    with pytest.raises(RuntimeError, match="more than the advertised 5000"):
        env.am.fetch("zenodo", "7", client=env.client)
    assert raw_entries(env) == []                                # no finished dest, no temp dir, no partial file
    assert ledger_rows(env, f"fetch-{env.host}-7-r3")["a.bin"]["status"] == "failed"
    assert env.am.budget._load() == {}                           # reservation released


def test_checksum_mismatch_is_failed_in_the_ledger_and_the_file_is_not_kept(env):
    zenodo_record(env, FILES, checksums={"a.bin": "0" * 32})
    with pytest.raises(RuntimeError, match="a.bin failed"):
        env.am.fetch("zenodo", "7", client=env.client)
    rows = ledger_rows(env, f"fetch-{env.host}-7-r3")
    assert rows["a.bin"]["status"] == "failed" and "md5" in rows["a.bin"]["error"]
    assert raw_entries(env) == []
    assert not list(env.data.rglob("a.bin"))                     # the bad file is nowhere on disk


def test_short_download_fails_the_size_check(env):
    zenodo_record(env, {"a.bin": b"A" * 5000})
    env.routes["/records/7/files/a.bin"] = b"A" * 4000
    env.routes["/records/7/export/json"]["files"]["entries"]["a.bin"]["checksum"] = "md5:" + md5(b"A" * 4000)
    with pytest.raises(RuntimeError, match="size 4000 != 5000"):
        env.am.fetch("zenodo", "7", client=env.client)
    assert raw_entries(env) == []


def dspace_item(srv, files, content_prefix="/api/content"):
    """files: {(bundle, name): bytes}"""
    srv.routes["/api/pid/find"] = {"uuid": "u1", "name": "Item", "lastModified": "2026-05-07T11:08:01.103+00:00"}
    bundles = {}
    for (b, n), data in files.items():
        bundles.setdefault(b, []).append((n, data))
    srv.routes["/api/core/items/u1/bundles"] = {"_embedded": {"bundles": [
        {"name": b, "_links": {"bitstreams": {"href": f"{srv.base}/api/core/bundles/{b}/bitstreams"}}} for b in bundles]},
        "page": {"totalPages": 1}}
    for b, lst in bundles.items():
        srv.routes[f"/api/core/bundles/{b}/bitstreams"] = {"_embedded": {"bitstreams": [
            {"name": n, "sizeBytes": len(d), "checkSum": {"checkSumAlgorithm": "MD5", "value": md5(d)},
             "_links": {"content": {"href": f"{srv.base}{content_prefix}/{b}/{n}"}}} for n, d in lst]},
            "page": {"totalPages": 1}}
        for n, d in lst:
            srv.routes[f"{content_prefix}/{b}/{n}"] = d


def zip_bytes():
    import io, zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("a.txt", "hello " * 100)
    return buf.getvalue()


def test_dspace_lists_bitstreams_and_downloads_with_md5(env):
    zipped = zip_bytes()
    files = {("ORIGINAL", "data.zip"): zipped, ("LICENSE", "license.txt"): b"CC-BY\n"}
    dspace_item(env, files)
    env.routes["/api/core/items/u1/bundles"]["_embedded"]["bundles"].append(
        {"name": "THUMBNAIL", "_links": {"bitstreams": {"href": f"{env.base}/nope"}}})   # derived bundle: never requested
    dest = env.am.fetch("dspace", "http://hdl.handle.net/11234/1-5419", client=env.client)
    assert env.reserved == [len(zipped) + 6] and env.hits("/nope") == 0
    assert dest.name == "11234__1-5419@20260507110801"
    assert (dest / "ORIGINAL" / "data.zip").read_bytes() == zipped
    assert "pid/find" in " ".join(env.requests) and not any("handle.net" in r for r in env.requests)


def test_a_robots_disallowed_url_is_never_requested(env):
    ok = {("ORIGINAL", "ok.bin"): b"x" * 100}
    dspace_item(env, ok)
    # second bitstream whose content link points under /private/, which robots.txt disallows
    env.routes["/api/core/bundles/ORIGINAL/bitstreams"]["_embedded"]["bitstreams"].append(
        {"name": "secret.bin", "sizeBytes": 10, "checkSum": {"checkSumAlgorithm": "MD5", "value": md5(b"0123456789")},
         "_links": {"content": {"href": f"{env.base}/private/secret.bin"}}})
    env.routes["/private/secret.bin"] = b"0123456789"
    with pytest.raises(RuntimeError, match="robots.txt disallows"):
        env.am.fetch("dspace", "11234/1-9", client=env.client)
    assert env.hits("/private/secret.bin") == 0
    rows = ledger_rows(env, f"fetch-{env.host}-11234__1-9-20260507110801")
    assert rows["ORIGINAL/secret.bin"]["status"] == "failed" and "robots" in rows["ORIGINAL/secret.bin"]["error"]
    assert raw_entries(env) == []
    log = [json.loads(l) for l in (env.data / "archive_fetch_requests.jsonl").read_text().splitlines()]
    assert any(r["url"].endswith("/private/secret.bin") and str(r["status"]).startswith("refused") for r in log)


def test_host_not_on_the_allowlist_is_refused_before_reserving(env):
    zenodo_record(env, FILES)
    (env.data / "allowed.txt").write_text("somewhere.else\n")
    with pytest.raises(env.am.Refused, match="not on allowlist"):
        env.am.fetch("zenodo", "7", client=env.client)
    assert env.reserved == [] and env.requests == []


# -- git ---------------------------------------------------------------------------------------------------------

def github_repo(srv, size_kb=100, sha="a" * 40):
    srv.routes["/ghapi/repos/o/r"] = {"size": size_kb, "default_branch": "main"}
    srv.routes[f"/ghapi/repos/o/r/commits/main"] = {"sha": sha}


def fake_clone(files, sha="a" * 40):
    def clone(url, ref, target, limit):
        (target / ".git").mkdir(parents=True)
        (target / ".git" / "HEAD").write_text("x")
        for n, b in files.items():
            (target / n).parent.mkdir(parents=True, exist_ok=True)
            (target / n).write_bytes(b)
        return sha
    return clone


def test_git_reserves_from_the_api_size_records_sha_and_one_ledger_row(env, monkeypatch):
    github_repo(env, size_kb=100)
    monkeypatch.setattr(env.am, "_clone", fake_clone({"a.xml": b"<x/>" * 10, "sub/b.mxl": b"zz"}))
    dest = env.am.fetch("git", "https://github.com/o/r", client=env.client)
    assert env.reserved == [env.am.GIT_FACTOR * 100 * 1024 + (1 << 20)]
    assert dest.name == "o__r@" + "a" * 12 and not (dest / ".git").exists() and (dest / "sub" / "b.mxl").exists()
    rows = ledger_rows(env, f"fetch-{env.host}-o__r-{'a' * 12}")
    assert list(rows) == ["o/r"] and rows["o/r"]["files"] == 2 and rows["o/r"]["bytes"] == 42 and rows["o/r"]["rev"] == "a" * 40
    assert json.loads((dest / ".fetch.json").read_text())["meta"]["sha"] == "a" * 40
    assert env.am.fetch("git", "https://github.com/o/r", client=env.client) == dest and len(env.reserved) == 1


def test_git_reservation_factor_can_be_raised_for_a_big_working_tree(env, monkeypatch):
    # OpenScore/StringQuartets checks out to more than 4x its pack, so one run needs a larger factor
    github_repo(env, size_kb=100)
    monkeypatch.setenv("OMR_GIT_FACTOR", "10")
    monkeypatch.setattr(env.am, "_clone", fake_clone({"a.xml": b"<x/>"}))
    env.am.fetch("git", "https://github.com/o/r", client=env.client)
    assert env.reserved == [10 * 100 * 1024 + (1 << 20)]

def test_git_refuses_when_robots_disallows_the_clone_path(env, monkeypatch):
    github_repo(env)
    env.routes["/ghapi/repos/o/r"]["size"] = 1
    monkeypatch.setattr(env.am, "GITHUB", env.base + "/blocked")
    monkeypatch.setattr(env.am, "_clone", lambda *a: pytest.fail("clone must not start"))
    with pytest.raises(env.am.Refused, match="robots"):
        env.am.fetch("git", "https://github.com/o/r", client=env.client)
    assert env.reserved == []


def local_repo(path, files):
    path.mkdir()
    run = lambda *a: subprocess.run(["git", "-C", str(path), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
    run("init", "-q", "-b", "main")
    for n, b in files.items():
        (path / n).write_bytes(b)
    run("add", "-A")
    run("commit", "-q", "-m", "c")
    return subprocess.run(["git", "-C", str(path), "rev-parse", "HEAD"], check=True, capture_output=True, text=True).stdout.strip()


def test_clone_returns_the_head_sha(env, tmp_path):
    sha = local_repo(tmp_path / "src", {"f.txt": b"hello"})
    assert env.am._clone(f"file://{tmp_path / 'src'}", "main", tmp_path / "out", 10**9) == sha


def test_clone_past_the_reservation_is_killed_and_leaves_nothing(env, tmp_path):
    local_repo(tmp_path / "src", {f"f{i}.bin": bytes([i]) * 200_000 for i in range(5)})   # ~1 MB of checkout
    with pytest.raises(env.am.Overrun):
        env.am._clone(f"file://{tmp_path / 'src'}", "main", tmp_path / "out", 100_000)
    assert not (tmp_path / "out").exists()


def dropping(body, cut, honour_range=True):
    """A file handler whose first answer promises the whole body but stops after `cut` bytes (a dropped connection);
    later requests with a Range header get the rest as 206 (or the whole body as 200 if honour_range is False)."""
    calls = []

    def handle(h):
        rng = h.headers.get("Range")
        calls.append(rng)
        if rng is None:
            h.send_response(200)
            h.send_header("Content-Length", str(len(body)))
            h.end_headers()
            h.wfile.write(body[:cut])
            h.wfile.flush()
            h.close_connection = True
            return
        start = int(rng.split("=")[1].rstrip("-"))
        part = body[start:] if honour_range else body
        h.send_response(206 if honour_range else 200)
        if honour_range:
            h.send_header("Content-Range", f"bytes {start}-{len(body) - 1}/{len(body)}")
        h.send_header("Content-Length", str(len(part)))
        h.end_headers()
        h.wfile.write(part)
    return handle, calls


def test_a_dropped_connection_resumes_from_the_byte_it_reached(env):
    body = bytes(range(256)) * 400
    zenodo_record(env, {"a.bin": body})
    env.am.CHUNK = 1000   # the 30,000 bytes before the drop arrive as whole chunks
    env.handlers["/records/7/files/a.bin"], calls = dropping(body, 30000)
    dest = env.am.fetch("zenodo", "7", client=env.client)
    assert (dest / "a.bin").read_bytes() == body
    assert calls == [None, "bytes=30000-"]


def test_a_server_that_ignores_the_range_request_fails_instead_of_appending(env):
    body = bytes(range(256)) * 400
    zenodo_record(env, {"a.bin": body})
    env.am.CHUNK = 1000   # the 30,000 bytes before the drop arrive as whole chunks
    env.handlers["/records/7/files/a.bin"], calls = dropping(body, 30000, honour_range=False)
    with pytest.raises(RuntimeError, match="a.bin failed: resume at byte 30000 refused: HTTP 200"):
        env.am.fetch("zenodo", "7", client=env.client)
    assert raw_entries(env) == [] and calls == [None, "bytes=30000-"]


def test_finished_download_logs_bytes_per_second_to_the_probe_log(env):   # T126 (F5)
    zenodo_record(env, FILES)
    env.am.fetch("zenodo", "7", client=env.client)
    rows = [json.loads(l) for l in open(env.data / "polite" / "probe_log.jsonl")]
    d = [r for r in rows if r.get("kind") == "download"]
    assert len(d) == 1 and d[0]["host"] == env.host and d[0]["bytes"] == sum(len(b) for b in FILES.values())
    assert d[0]["seconds"] > 0 and d[0]["bytes_per_s"] > 0
