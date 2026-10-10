"""repo_fetch (B6): every downloaded file goes through the store's sniff/decode rules, failures land in the
ledger, nothing touches the network (hf_info and the snapshot download are faked)."""
import importlib
import io
import json

import pytest
from PIL import Image


@pytest.fixture
def rf(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    monkeypatch.setenv("OMR_BUDGET_BYTES", str(10**14))
    monkeypatch.setenv("OMR_FS_MIN_FREE", "0")
    (tmp_path / "allowed.txt").write_text("huggingface.co\n")   # own allowlist: other tests reload polite with theirs
    monkeypatch.setenv("OMR_ALLOWLIST", str(tmp_path / "allowed.txt"))
    import ingest.store, ingest.budget, ingest.polite, ingest.repo_fetch
    for m in (ingest.store, ingest.budget, ingest.polite, ingest.repo_fetch):
        importlib.reload(m)
    return ingest.repo_fetch


def png(k=1):
    b = io.BytesIO()
    Image.new("RGB", (16, 16), (k, 0, 0)).save(b, "PNG")
    return b.getvalue()


GOOD = png()
FILES = {
    "ok.png": GOOD,
    "cut.png": GOOD[: len(GOOD) // 2],                       # truncated image
    "ok.parquet": b"PAR1" + b"x" * 40 + b"PAR1",
    "cut.parquet": b"PAR1" + b"x" * 40,                      # no footer magic
    "ok.json": b'{"rows": [1, 2]}',
    "err.json": b'{"error": "Not Found"}',                    # API error body saved as a file
    "html.json": b"<html><body>403</body></html>",
    "ok.zip": None,                                           # built below
    "cut.zip": None,
    "README.md": b"# readme\n",                               # no known kind: size check only
}
buf = io.BytesIO()
import zipfile
with zipfile.ZipFile(buf, "w") as z:
    z.writestr("a.txt", "hello " * 100)
FILES["ok.zip"] = buf.getvalue()
FILES["cut.zip"] = buf.getvalue()[:-30]
SHOULD_FAIL = {"cut.png", "cut.parquet", "err.json", "html.json", "cut.zip"}


def fake_repo(rf, monkeypatch, files, listed_sizes=None, gated=False):
    sizes = listed_sizes or {n: len(b) for n, b in files.items()}
    monkeypatch.setattr(rf, "hf_info", lambda kind, rid, rev="main": {
        "sha": "a" * 40, "gated": gated, "siblings": [{"rfilename": n, "size": sizes[n]} for n in files]})

    def snapshot(repo_id, repo_type, revision, local_dir, allow_patterns):
        for n, b in files.items():
            (local_dir / n).parent.mkdir(parents=True, exist_ok=True)
            (local_dir / n).write_bytes(b)
    monkeypatch.setattr(rf, "_snapshot_download", snapshot)


def test_every_file_is_verified_and_failures_are_in_the_ledger(rf, monkeypatch):
    fake_repo(rf, monkeypatch, FILES)
    rf.fetch_hf("hf-dataset", "o/r")
    latest = rf.store.Ledger(rf.stage_name("o/r", "a" * 40, None)).latest()
    failed = {i for i, r in latest.items() if r["status"] == "failed"}
    assert failed == SHOULD_FAIL, {i: r["error"] for i, r in latest.items()}
    assert {i for i, r in latest.items() if r["status"] == "done"} == set(FILES) - SHOULD_FAIL
    assert latest["ok.png"]["sha256"] and latest["ok.png"]["bytes"] == len(GOOD)
    assert "error" in latest["err.json"]["error"] and "truncated" in latest["cut.parquet"]["error"]


def test_unverifiable_kind_is_marked_size_only(rf, monkeypatch):
    fake_repo(rf, monkeypatch, FILES)
    rf.fetch_hf("hf-dataset", "o/r")
    latest = rf.store.Ledger(rf.stage_name("o/r", "a" * 40, None)).latest()
    assert latest["README.md"]["verified"] == "size-only" and latest["ok.png"]["verified"] == "png"


def test_size_mismatch_and_missing_file_fail(rf, monkeypatch):
    fake_repo(rf, monkeypatch, {"a.png": GOOD, "b.png": GOOD}, listed_sizes={"a.png": len(GOOD) + 1, "b.png": len(GOOD)})
    real = rf._snapshot_download
    monkeypatch.setattr(rf, "_snapshot_download",
                        lambda **kw: (real(**kw), (kw["local_dir"] / "b.png").unlink()))
    rf.fetch_hf("hf-dataset", "o/s")
    latest = rf.store.Ledger(rf.stage_name("o/s", "a" * 40, None)).latest()
    assert "size" in latest["a.png"]["error"] and "missing" in latest["b.png"]["error"]


def test_gated_repo_refused_before_any_download(rf, monkeypatch):
    fake_repo(rf, monkeypatch, {"a.png": GOOD}, gated=True)
    monkeypatch.setattr(rf, "_snapshot_download", lambda **kw: pytest.fail("downloaded a gated repo"))
    with pytest.raises(rf.Refused):
        rf.fetch_hf("hf-dataset", "o/g")


def test_reservation_released_even_when_download_fails(rf, monkeypatch):
    fake_repo(rf, monkeypatch, {"a.png": GOOD})
    monkeypatch.setattr(rf, "_snapshot_download", lambda **kw: (_ for _ in ()).throw(OSError("net down")))
    with pytest.raises(OSError):
        rf.fetch_hf("hf-dataset", "o/f")
    assert rf.budget.status()["reserved"] == 0


def test_docstring_states_who_does_the_transfer(rf):
    assert "huggingface_hub" in rf.__doc__ and "not Polite" in rf.__doc__


def test_jsonl_named_dot_json_verifies_but_broken_line_fails(rf, monkeypatch):
    files = {"train.json": b'{"a": 1}\n{"a": 2}\n{"a": 3}\n', "bad.json": b'{"a": 1}\n{"a": \n'}
    fake_repo(rf, monkeypatch, files)
    rf.fetch_hf("hf-dataset", "o/jl")
    latest = rf.store.Ledger(rf.stage_name("o/jl", "a" * 40, None)).latest()
    assert latest["train.json"]["status"] == "done", latest["train.json"]
    assert latest["bad.json"]["status"] == "failed"


def test_second_fetch_with_other_patterns_or_revision_reconciles(rf, monkeypatch):
    fake_repo(rf, monkeypatch, {"a.png": GOOD, "b.png": GOOD})
    rf.fetch_hf("hf-dataset", "o/m", allow_patterns=["a.png"])
    rf.fetch_hf("hf-dataset", "o/m", allow_patterns=["b.png"])   # other patterns: different file set
    rf.fetch_hf("hf-dataset", "o/m")                             # everything
    fake_repo(rf, monkeypatch, {"c.png": GOOD})                  # new revision with a different file set
    monkeypatch.setattr(rf, "hf_info", lambda kind, rid, rev="main": {
        "sha": "b" * 40, "gated": False, "siblings": [{"rfilename": "c.png", "size": len(GOOD)}]})
    rf.fetch_hf("hf-dataset", "o/m")


def test_jsonl_rows_shaped_like_messages_are_data(rf, monkeypatch):
    fake_repo(rf, monkeypatch, {"chat.json": b'{"message": "hi"}\n{"message": "yo"}\n'})
    rf.fetch_hf("hf-dataset", "o/ch")
    assert rf.store.Ledger(rf.stage_name("o/ch", "a" * 40, None)).latest()["chat.json"]["status"] == "done"
