"""G1 proofs: bad files are quarantined, a killed stage resumes without duplicates, failures are reported."""
import importlib
import io
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
from PIL import Image


@pytest.fixture
def store(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    import ingest.store as s
    return importlib.reload(s)


def jpeg(seed: int, size: int = 64) -> bytes:
    import random
    rnd = random.Random(seed)
    im = Image.frombytes("L", (size, size), bytes(rnd.randrange(256) for _ in range(size * size)))
    buf = io.BytesIO()
    im.save(buf, "JPEG")
    return buf.getvalue()


def test_good_file_stored_by_hash(store):
    data = jpeg(1)
    sha = store.put(data, {"source": "t"}, expected_kind="jpeg", content_length=len(data))
    assert store.path_for(sha).read_bytes() == data


def test_truncated_and_html_quarantined(store, tmp_path):
    good = jpeg(2, size=512)
    cases = {  # name: (bytes, expected_kind, content_length, reason must contain)
        "truncated": (good[: int(len(good) * 0.9)], "jpeg", None, "does not decode"),
        "html-as-jpg": (b"<!DOCTYPE html><html><body>403 Forbidden</body></html>", None, None, "html"),
        "short-read": (good, "jpeg", len(good) + 10, "content-length"),
    }
    for name, (data, kind, clen, why) in cases.items():
        with pytest.raises(store.Rejected, match=why):
            store.put(data, {"source": name}, expected_kind=kind, content_length=clen)
    assert not (tmp_path / "store").exists()
    reasons = [json.loads(p.read_text())["reason"] for p in (tmp_path / "quarantine").rglob("*.json")]
    assert len(reasons) == 3, reasons


WORKER = r'''
import io, sys, time
sys.path.insert(0, sys.argv[1])
from PIL import Image
import ingest.store as s
items = {f"i{n:03d}": {"source": "bad" if n % 33 == 0 else "ok"} for n in range(100)}
def fn(item, meta):
    n = int(item[1:])
    if meta["source"] == "bad":
        data = b"<html>not an image</html>"
    else:
        im = Image.new("L", (32, 32), color=n); buf = io.BytesIO(); im.save(buf, "PNG"); data = buf.getvalue()
    s.put(data, meta, expected_kind="png")
    time.sleep(float(sys.argv[2]))
print(s.run_stage(s.Ledger("toy"), items, fn))
'''


def test_kill_at_half_then_resume_is_identical(tmp_path):
    repo = str(Path(__file__).resolve().parent.parent)
    env = dict(os.environ, OMR_DATA=str(tmp_path))
    p = subprocess.Popen([sys.executable, "-c", WORKER, repo, "0.02"], env=env)
    ledger_dir = tmp_path / "ledger" / "toy"
    while not (ledger_dir / "w0.jsonl").exists() or sum(1 for _ in open(ledger_dir / "w0.jsonl")) < 50:
        time.sleep(0.01)
    os.kill(p.pid, signal.SIGKILL)
    p.wait()
    out = subprocess.run([sys.executable, "-c", WORKER, repo, "0"], env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    counts = eval(out.stdout.strip().splitlines()[-1])
    assert counts == {"done": 96, "failed": 4, "skipped": 0}, counts
    stored = [p for p in (tmp_path / "store").rglob("*") if p.is_file() and p.suffix != ".json" and not p.name.startswith(".")]
    assert len(stored) == 96  # no duplicates; a SIGKILL may legitimately leave one dot-prefixed temp file
    rows = [l for l in open(ledger_dir / "w0.jsonl").read().splitlines() if l.endswith("}")]
    assert len(rows) == 100  # each item recorded exactly once: the rerun skipped finished work


def test_unparseable_files_appear_in_failure_report(store):
    items = {f"i{n}": {"source": "archiveA" if n < 50 else "archiveB"} for n in range(100)}
    bad = {"i3", "i40", "i77"}  # 3%
    def fn(item, meta):
        data = b"\x89PNG\r\n\x1a\ngarbage" if item in bad else jpeg(int(item[1:]))
        store.put(data, meta)
    counts = store.run_stage(store.Ledger("t"), items, fn)
    assert counts["failed"] == 3
    report = store.Ledger("t").failure_report()
    assert sum(report.values()) == 3 and any(k.startswith("archiveB") for k in report)


def test_reconcile_refuses_missing_items(store):
    led = store.Ledger("r")
    led.record("a", "done")
    with pytest.raises(RuntimeError):
        led.reconcile({"a", "b"})


def test_no_expected_kind_rejects_text_html_unknown(store):
    for name, data in {"404": b"404 Not Found", "html": b"<html><body>x</body></html>", "junk": b"\x01\x02\x03"}.items():
        with pytest.raises(store.Rejected):
            store.put(data, {"source": name})


def test_no_expected_kind_accepts_wellformed_xml_json_only(store):
    store.put(b'<?xml version="1.0"?><score-partwise/>', {"source": "x"})
    store.put(b'{"a": 1}', {"source": "j"})
    with pytest.raises(store.Rejected, match="well-formed"):
        store.put(b'<?xml version="1.0"?><a><b></a>', {"source": "x2"})
    with pytest.raises(store.Rejected, match="well-formed"):
        store.put(b'{"a": ', {"source": "j2"})


def test_pdf_without_eof_rejected_with_eof_accepted(store):
    body = b"%PDF-1.4\n" + b"x" * 500
    with pytest.raises(store.Rejected, match="EOF"):
        store.put(body, {"source": "p"}, expected_kind="pdf")
    store.put(body + b"\n%%EOF\n", {"source": "p"}, expected_kind="pdf")


def test_expected_kind_mismatch_rejected(store):
    from PIL import Image as I
    buf = io.BytesIO(); I.new("L", (8, 8)).save(buf, "PNG")
    with pytest.raises(store.Rejected, match="expected jpeg, got png"):
        store.put(buf.getvalue(), {"source": "m"}, expected_kind="jpeg")


def test_ledger_survives_torn_line_in_the_middle(store):
    led = store.Ledger("torn")
    led.record("a", "done")
    with open(led.path, "a") as f:
        f.write('{"item": "b", "stage": "torn", "stat')  # killed writer, no newline
    led.record("c", "done")  # the next run appends
    rows = led.latest()
    assert set(rows) == {"a", "c"} and led.unparseable_lines == 1
    led.record("b", "done")
    assert set(led.latest()) == {"a", "b", "c"}


def test_put_repairs_missing_sidecar(store):
    data = jpeg(5)
    sha = store.put(data, {"source": "s"}, expected_kind="jpeg")
    sidecar = store.path_for(sha).with_name(sha + ".json")
    sidecar.unlink()  # crash between data rename and sidecar write
    assert store.put(data, {"source": "s2"}, expected_kind="jpeg") == sha
    assert json.loads(sidecar.read_text())["sha256"] == sha
    assert not list(sidecar.parent.glob(".*.tmp"))


def test_failure_report_groups_by_era(store):
    items = {f"i{n}": {"source": "s", "era": "1500s" if n < 2 else "1700s"} for n in range(4)}
    def fn(item, meta):
        if item != "i3":
            raise store.Rejected("bad")
    store.run_stage(store.Ledger("era"), items, fn)
    report = store.Ledger("era").failure_report("era")
    assert report == {"1500s: bad": 2, "1700s: bad": 1}, report


# ---- round-2 audit: B3 ordering, B5 error bodies, atomic write, quarantine bytes, last row wins ------
def test_later_done_from_other_worker_beats_earlier_failed(store, monkeypatch):
    """B3: w1 failed first, w0 done later. File-name order would make w1's 'failed' win."""
    monkeypatch.setattr(store, "_now", lambda: "2026-10-10T10:00:00Z")
    store.Ledger("s", worker="w1").record("a", "failed", "boom")
    monkeypatch.setattr(store, "_now", lambda: "2026-10-10T10:05:00Z")
    store.Ledger("s", worker="w0").record("a", "done")
    assert store.Ledger("s").latest()["a"]["status"] == "done"


def test_same_second_rows_across_workers_ordered_by_write_order(store, monkeypatch):
    monkeypatch.setattr(store, "_now", lambda: "2026-10-10T10:00:00Z")  # `at` has 1 s resolution
    store.Ledger("s", worker="w1").record("a", "failed", "boom")
    store.Ledger("s", worker="w0").record("a", "done")
    assert store.Ledger("s").latest()["a"]["status"] == "done"


def test_last_row_in_one_file_wins(store):
    led = store.Ledger("s")
    led.record("a", "failed", "first try")
    led.record("a", "done")
    assert led.latest()["a"]["status"] == "done"
    assert led.done() == {"a"}


@pytest.mark.parametrize("body", [
    b'{"error": "Not Found", "status": 404}',
    b'{"message": "Not Found"}',
    b'{"errors": [{"detail": "rate limited"}]}',
])
def test_json_error_envelope_rejected(store, body):
    for kind in (None, "json"):
        with pytest.raises(store.Rejected, match="error"):
            store.put(body, {"source": "api"}, expected_kind=kind)


def test_oai_pmh_error_rejected_but_real_response_kept(store):
    err = (b'<?xml version="1.0"?><OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
           b'<error code="badArgument">no</error></OAI-PMH>')
    ok = (b'<?xml version="1.0"?><OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/">'
          b'<ListRecords><record/></ListRecords></OAI-PMH>')
    for kind in (None, "xml"):
        with pytest.raises(store.Rejected, match="error"):
            store.put(err, {"source": "oai"}, expected_kind=kind)
    store.put(ok, {"source": "oai"}, expected_kind="xml")
    store.put(b'{"items": [1, 2], "message": "ok"}', {"source": "api"}, expected_kind="json")


def test_error_body_where_image_expected_is_rejected(store):
    with pytest.raises(store.Rejected):
        store.put(b'{"error": "Not Found"}', {"source": "iiif"}, expected_kind="jpeg")


def test_crash_mid_write_leaves_no_final_file(store, tmp_path, monkeypatch):
    data = jpeg(7)
    real = Path.write_bytes

    def torn(self, content):
        real(self, content[: len(content) // 2])
        raise OSError("disk died mid-write")
    monkeypatch.setattr(Path, "write_bytes", torn)
    with pytest.raises(OSError):
        store.put(data, {"source": "t"}, expected_kind="jpeg")
    monkeypatch.undo()
    final = store.path_for(__import__("hashlib").sha256(data).hexdigest())
    assert not final.exists()
    store.put(data, {"source": "t"}, expected_kind="jpeg")  # a retry succeeds and is intact
    assert final.read_bytes() == data


def test_quarantine_keeps_the_bytes(store, tmp_path):
    bad = b"<html><body>403</body></html>"
    sha = __import__("hashlib").sha256(bad).hexdigest()
    with pytest.raises(store.Rejected):
        store.put(bad, {"source": "t"})
    assert (tmp_path / "quarantine" / sha[:2] / sha).read_bytes() == bad


def test_reconcile_refuses_rows_not_in_inputs(store):
    led = store.Ledger("s")
    led.record("a", "done")
    led.record("stray", "done")
    with pytest.raises(RuntimeError, match="not in inputs"):
        led.reconcile({"a"})


def test_body_longer_than_content_length_rejected(store):
    data = jpeg(7)
    with pytest.raises(store.Rejected, match="content-length"):
        store.put(data, {"source": "t"}, expected_kind="jpeg", content_length=len(data) - 5)


def test_sidecar_keeps_every_input_field_next_to_sha256(store):
    data = jpeg(8)
    record = {"source": "imslp", "url": "https://example.org/a.jpg", "era": "1850", "page": 3}
    sha = store.put(data, record, expected_kind="jpeg")
    meta = json.loads(store.path_for(sha).with_name(sha + ".json").read_text())
    assert {k: meta[k] for k in record} == record and meta["sha256"] == sha


def test_big_endian_tiff_accepted(store):
    buf = io.BytesIO()
    Image.new("L", (8, 8), 9).save(buf, "TIFF")
    le = buf.getvalue()
    assert le.startswith(b"II*\x00")
    be = _tiff_big_endian()
    assert be.startswith(b"MM\x00*")
    assert store.verify(be, "tiff", len(be)) == "tiff"
    store.put(be, {"source": "t"}, expected_kind="tiff")


def _tiff_big_endian() -> bytes:
    """Minimal 1x1 8-bit grayscale big-endian TIFF, hand-built (PIL only writes little-endian)."""
    import struct
    entries = [(256, 3, 1, 1), (257, 3, 1, 1), (258, 3, 1, 8), (262, 3, 1, 1),
               (273, 4, 1, 8 + 2 + 12 * 8 + 4), (277, 3, 1, 1), (278, 3, 1, 1), (279, 4, 1, 1)]
    out = b"MM\x00*" + struct.pack(">I", 8) + struct.pack(">H", len(entries))
    for tag, typ, n, val in entries:
        out += struct.pack(">HHI", tag, typ, n) + (struct.pack(">HH", val, 0) if typ == 3 else struct.pack(">I", val))
    return out + struct.pack(">I", 0) + b"\x80"


@pytest.mark.parametrize("body,kind", [
    (b'{"message": "API rate limit exceeded for 1.2.3.4", "documentation_url": "https://docs.github.com/rest"}', "json"),
    (b'<?xml version="1.0" encoding="UTF-8"?><Error><Code>NoSuchKey</Code><Message>gone</Message></Error>', "xml"),
    (b'[{"error": "Not Found"}, {"error": "Not Found"}]', "json"),
])
def test_remaining_error_bodies_rejected(store, body, kind):
    for k in (None, kind):
        with pytest.raises(store.Rejected, match="error"):
            store.put(body, {"source": "api"}, expected_kind=k)


@pytest.mark.parametrize("body", [
    b'{"items": [1], "errors": []}',
    b'{"data": [1, 2], "error": null}',
    b'[{"id": 1, "error": null}, {"id": 2, "error": null}]',
])
def test_valid_json_with_empty_error_fields_kept(store, body):
    store.put(body, {"source": "api"}, expected_kind="json")


def test_threads_writing_the_same_path_do_not_collide_on_the_temp(tmp_path):
    """B18: the temp name was per process, so two threads' renames raced (FileNotFoundError)."""
    import threading
    from ingest import store
    errors = []

    def go(k):
        try:
            for i in range(200):
                store._atomic_write(tmp_path / "same.json", json.dumps({"k": k, "i": i}))
        except Exception as e:
            errors.append(e)
    ts = [threading.Thread(target=go, args=(k,)) for k in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]
    assert not errors, errors[:2]


@pytest.mark.parametrize("body,kind", [
    (b'{}', "json"),                                                                  # Internet Archive: missing item
    (b'{"success": false, "data": []}', "json"),
    (b'{"code": 429, "msg": "too many requests"}', "json"),
    (b'{"fault": {"faultstring": "Invalid ApiKey", "detail": {"errorcode": "oauth.v2.InvalidApiKey"}}}', "json"),
    (b'{"Message": "User is not authorized to access this resource"}', "json"),       # AWS API gateway
    (b'{"title": "Not Found", "status": 404}', "json"),
    (b'<?xml version="1.0"?><response><error>rate limit exceeded</error></response>', "xml"),   # no code attribute
    (b'<?xml version="1.0"?><error><reason>nope</reason></error>', "xml"),
])
def test_more_error_body_shapes_rejected(store, body, kind):
    for k in (None, kind):
        with pytest.raises(store.Rejected, match="error"):
            store.put(body, {"source": "api"}, expected_kind=k)


@pytest.mark.parametrize("body", [
    b'{"title": "Sonata in C", "status": "published"}',
    b'{"title": "Sonata in C", "status": 200, "message": "ok"}',
    b'{"success": true, "data": [1]}',
    b'{"fault_lines": 3, "name": "x"}',
])
def test_data_that_looks_a_little_like_an_error_is_kept(store, body):
    store.put(body, {"source": "api"}, expected_kind="json")


def test_empty_error_element_in_xml_data_is_kept(store):
    store.put(b'<?xml version="1.0"?><score-partwise><part><error/></part></score-partwise>', {"source": "x"}, expected_kind="xml")


def test_a_later_failed_row_replaces_an_earlier_done_row(store):
    """N06: the latest row wins whichever status it has; a re-check that fails must not be hidden by an old done."""
    led = store.Ledger("s")
    led.record("a", "done")
    led.record("a", "failed", "later check failed")
    assert led.latest()["a"]["status"] == "failed" and led.done() == set()


# ---- round-5 audit: error bodies with extra keys are errors; data that merely has an "ok"/"message" key is data ----

@pytest.mark.parametrize("body", [
    b'{"message": "Not Found", "requestId": "abc-123"}',
    b'{"message": "Slow down", "retry_after": 30}',
    b'{"message": "Not Found", "httpStatus": 404}',
    b'{"message": "Bad gateway", "meta": {"status": 502}}',
    b'{"error_description": "x", "message": "Forbidden", "status_code": 403}',
    b'{"ok": false, "message": "no such item", "requestId": "r1"}',
    b'{"type": "about:blank", "title": "Not Found", "status": 404, "detail": "no item 5", "instance": "/items/5"}',
    b'{"timestamp": "2026-10-10", "status": 500, "path": "/api/x", "message": "boom"}',
    b'{"message": "Please wait", "retry_after": 30}',                 # a message that says nothing, a key only errors have
    b'{"message": "Please wait", "meta": {"status": 503}}',
    b'{"msg": "hold on", "requestId": "r-9"}',
])
def test_error_bodies_with_extra_keys_rejected(store, body):
    for k in (None, "json"):
        with pytest.raises(store.Rejected, match="error"):
            store.put(body, {"source": "api"}, expected_kind=k)


@pytest.mark.parametrize("body", [
    b'{"message": "Allegro con brio"}',
    b'{"message": "Andante"}',
    b'{"id": 1, "ok": false, "title": "Mass in B minor"}',
    b'{"id": 7, "success": false, "composer": "Bach", "data": [1]}',
])
def test_real_records_with_message_or_ok_keys_kept(store, body):
    store.put(body, {"source": "api"}, expected_kind="json")


def test_oai_error_element_with_a_code_and_no_text_is_rejected(store):
    body = b'<?xml version="1.0"?><OAI-PMH><error code="noRecordsMatch"/></OAI-PMH>'
    for k in (None, "xml"):
        with pytest.raises(store.Rejected, match="error"):
            store.put(body, {"source": "oai"}, expected_kind=k)
