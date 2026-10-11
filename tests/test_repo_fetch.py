"""repo_fetch (B6): every downloaded file goes through the store's sniff/decode rules, failures land in the
ledger, nothing touches the network (hf_info and the snapshot download are faked)."""
import importlib
import io
import json
from pathlib import Path

import yaml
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
    monkeypatch.setattr(ingest.budget, "measured_usage", lambda root=None, force=False: 0)  # du of the whole project takes ~10 s a call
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


def granted_sources(tmp_path, monkeypatch, rows):
    d = tmp_path / "sources"
    d.mkdir()
    for i, (url, access) in enumerate(rows):
        (d / f"s{i}.yaml").write_text(f"id: s{i}\nurl: {url}\naccess: \"{access}\"\n")
    monkeypatch.setenv("OMR_SOURCES", str(d))


def test_gated_repo_with_access_granted_in_its_source_row_is_fetched(rf, monkeypatch, tmp_path):
    # Ruggero signed off the auto-gated eval sets (STATE RUGGERO_ASKS 2); the source row is the record of that
    granted_sources(tmp_path, monkeypatch, [("https://huggingface.co/datasets/o/g", "auto-gated; ACCESS GRANTED 2026-10-10")])
    fake_repo(rf, monkeypatch, {"a.png": GOOD}, gated="auto")
    rf.fetch_hf("hf-dataset", "o/g")
    assert rf.store.Ledger(rf.stage_name("o/g", "a" * 40, None)).latest()["a.png"]["status"] == "done"


@pytest.mark.parametrize("url,access", [
    ("https://huggingface.co/datasets/o/other", "ACCESS GRANTED 2026-10-10"),   # granted is another repo
    ("https://huggingface.co/datasets/o/g", "auto-gated; requested, waiting on owner"),  # not granted
    ("https://huggingface.co/datasets/o/gg", "ACCESS GRANTED"),                 # prefix of the name is not the name
    ("https://huggingface.co/o/g", "ACCESS GRANTED"),                           # the MODEL o/g, not the dataset
])
def test_gated_repo_without_its_own_grant_is_still_refused(rf, monkeypatch, tmp_path, url, access):
    granted_sources(tmp_path, monkeypatch, [(url, access)])
    fake_repo(rf, monkeypatch, {"a.png": GOOD}, gated="auto")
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


# ---- B15 (audit round 4): the expected file set must be the one huggingface_hub downloads --------------

NESTED = {"images/a/ok.png": GOOD, "images/a/cut.png": GOOD[: len(GOOD) // 2], "data/train/x.parquet": b"PAR1" + b"x" * 40,
          "data/y.parquet": b"PAR1" + b"x" * 40, "train.json": b'{"a": [1]}', "train/z.json": b'{"a": [2]}',
          "other/train.json": b'{"a": [3]}', "README.md": b"#"}


def hub_like_repo(rf, monkeypatch, files):
    from huggingface_hub.utils import filter_repo_objects
    monkeypatch.setattr(rf, "hf_info", lambda kind, rid, rev="main": {
        "sha": "b" * 40, "gated": False, "siblings": [{"rfilename": n, "size": len(b)} for n, b in files.items()]})

    def snapshot(repo_id, repo_type, revision, local_dir, allow_patterns):
        for n in filter_repo_objects(list(files), allow_patterns=allow_patterns):   # what huggingface_hub really downloads
            (local_dir / n).parent.mkdir(parents=True, exist_ok=True)
            (local_dir / n).write_bytes(files[n])
    monkeypatch.setattr(rf, "_snapshot_download", snapshot)


@pytest.mark.parametrize("pats", [["images/"], ["data/*.parquet"], ["train*"], ["*.json", "images/a/ok.png"]])
def test_expected_files_are_exactly_those_hub_downloads(rf, monkeypatch, pats):
    from huggingface_hub.utils import filter_repo_objects
    hub_like_repo(rf, monkeypatch, NESTED)
    reserved = []
    real = rf.budget.reserve
    monkeypatch.setattr(rf.budget, "reserve", lambda who, n: (reserved.append(n), real(who, n))[1])
    dest = rf.fetch_hf("hf-dataset", "o/p", allow_patterns=pats)
    want = set(filter_repo_objects(list(NESTED), allow_patterns=pats))
    on_disk = {str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file() and p.name != ".fetch.json"}
    ledger = rf.store.Ledger(rf.stage_name("o/p", "b" * 40, pats)).latest()
    assert on_disk == want == set(ledger), (pats, on_disk, want, set(ledger))
    assert reserved[0] >= sum(len(NESTED[n]) for n in want)


def test_truncated_image_under_a_directory_pattern_is_caught(rf, monkeypatch):
    hub_like_repo(rf, monkeypatch, NESTED)
    rf.fetch_hf("hf-dataset", "o/q", allow_patterns=["images/"])
    ledger = rf.store.Ledger(rf.stage_name("o/q", "b" * 40, ["images/"])).latest()
    assert ledger["images/a/cut.png"]["status"] == "failed" and ledger["images/a/ok.png"]["status"] == "done"


def test_a_downloaded_file_that_was_not_listed_or_verified_fails_the_fetch(rf, monkeypatch):
    fake_repo(rf, monkeypatch, {"a.png": GOOD})
    real = rf._snapshot_download

    def snapshot(**kw):
        real(**kw)
        (kw["local_dir"] / "sneaky.png").write_bytes(GOOD[:10])
    monkeypatch.setattr(rf, "_snapshot_download", snapshot)
    with pytest.raises(RuntimeError, match="sneaky.png"):
        rf.fetch_hf("hf-dataset", "o/sn")
    assert rf.budget.status()["reserved"] == 0


def test_hub_bookkeeping_files_are_not_mistaken_for_unverified_downloads(rf, monkeypatch):
    fake_repo(rf, monkeypatch, {"a.png": GOOD})
    real = rf._snapshot_download

    def snapshot(**kw):
        real(**kw)
        (kw["local_dir"] / ".cache" / "huggingface" / "download").mkdir(parents=True)
        (kw["local_dir"] / ".cache" / "huggingface" / "download" / "a.png.metadata").write_text("x")
    monkeypatch.setattr(rf, "_snapshot_download", snapshot)
    rf.fetch_hf("hf-dataset", "o/bk")


# ---- N03: files over BIG are checked by magic bytes only ---------------------------------------------

def test_big_file_with_wrong_magic_fails(rf, monkeypatch, tmp_path):
    monkeypatch.setattr(rf, "BIG", 100)
    p = tmp_path / "x.png"
    p.write_bytes(b"<html><body>" + b"x" * 500)
    with pytest.raises(rf.store.Rejected, match="expected png"):
        rf.verify_file(p, None)
    p.write_bytes(GOOD + b"x" * 500)   # right magic: accepted without a full decode
    assert rf.verify_file(p, None) == "png"
    q = tmp_path / "x.parquet"
    q.write_bytes(b"PAR1" + b"x" * 500)
    with pytest.raises(rf.store.Rejected, match="PAR1"):
        rf.verify_file(q, None)


def test_two_pattern_sets_on_one_revision_each_get_their_own_folder_and_manifest(rf, monkeypatch):
    """Follow-up to B15: .fetch.json must describe every file in its folder."""
    hub_like_repo(rf, monkeypatch, NESTED)
    a = rf.fetch_hf("hf-dataset", "o/two", allow_patterns=["images/"])
    b = rf.fetch_hf("hf-dataset", "o/two", allow_patterns=["data/*.parquet"])
    assert a != b
    for dest in (a, b):
        meta = json.loads((dest / ".fetch.json").read_text())
        on_disk = {str(p.relative_to(dest)) for p in dest.rglob("*") if p.is_file() and p.name != ".fetch.json"}
        assert meta["files"] == len(on_disk) and on_disk, (dest, meta, on_disk)
    assert rf.fetch_hf("hf-dataset", "o/two", allow_patterns=["images/"]) == a   # same patterns: same folder


@pytest.mark.parametrize("patterns", [["IMAGES/"], ["nomatch/*"]])
def test_pattern_matching_no_file_fails_loudly(rf, monkeypatch, patterns):
    """Round 5: a pattern that matches nothing used to return success with ledger 0/0/0."""
    hub_like_repo(rf, monkeypatch, NESTED)
    with pytest.raises(RuntimeError, match="matches no file"):
        rf.fetch_hf("hf-dataset", "o/none", allow_patterns=patterns)
    assert not list((rf.store.ROOT / "raw").rglob(".fetch.json"))   # no manifest claiming success


def test_every_real_registry_row_parses_with_a_url():
    # granted() reads every row; one unparseable row (an unquoted "a: b" value) made every gated fetch crash
    rows = sorted((Path(__file__).resolve().parent.parent / "registry" / "sources").glob("*.yaml"))
    assert rows
    for f in rows:
        row = yaml.safe_load(f.read_text())
        assert isinstance(row, dict) and row.get("url"), f


def test_file_with_no_listed_size_is_refused_before_any_reservation_or_download(rf, monkeypatch):
    """Issue #12: a file the listing gives no size for used to reserve 0 bytes and skip its size check."""
    fake_repo(rf, monkeypatch, {"a.png": GOOD, "big.bin": b"x" * 10}, listed_sizes={"a.png": len(GOOD), "big.bin": None})
    downloads, reservations = [], []
    monkeypatch.setattr(rf, "_snapshot_download", lambda **kw: downloads.append(kw))
    monkeypatch.setattr(rf.budget, "reserve", lambda *a, **k: reservations.append(a))
    with pytest.raises(RuntimeError, match="big.bin"):
        rf.fetch_hf("hf-dataset", "o/nosize")
    assert downloads == [] and reservations == []
