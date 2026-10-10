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
    while not ledger_dir.exists() or sum(1 for _ in open(ledger_dir / "w0.jsonl")) < 50:
        time.sleep(0.01)
    os.kill(p.pid, signal.SIGKILL)
    p.wait()
    out = subprocess.run([sys.executable, "-c", WORKER, repo, "0"], env=env, capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    counts = eval(out.stdout.strip().splitlines()[-1])
    assert counts == {"done": 96, "failed": 4, "skipped": 0}, counts
    stored = [p for p in (tmp_path / "store").rglob("*") if p.is_file() and p.suffix != ".json"]
    assert len(stored) == 96  # no duplicates, no temp leftovers
    assert not list((tmp_path / "store").rglob(".*.tmp"))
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
