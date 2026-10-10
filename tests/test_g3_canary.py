"""G3 proofs: a canary that is 90% duplicates blocks the bulk run; a clean one allows it; no canary, no bulk."""
import importlib

import pytest


@pytest.fixture
def cn(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    import ingest.canary as c
    return importlib.reload(c)


def items(n, dup_every=None, bad_every=None):
    out = []
    for i in range(n):
        sha = "same" if dup_every and i % dup_every else f"s{i}"
        out.append({"decoded": not (bad_every and i % bad_every == 0), "sha": sha, "bytes": 150_000, "seconds": 1.0})
    return out


def test_ninety_percent_duplicates_blocks_bulk(cn):
    v = cn.judge("dupsource", "fetch", items(1000, dup_every=10))
    assert v["verdict"] == "FAIL" and any("duplicate" in f for f in v["fails"])
    assert not cn.bulk_allowed("dupsource", "fetch")


def test_clean_canary_allows_bulk(cn):
    assert cn.judge("good", "fetch", items(1000))["verdict"] == "PASS"
    assert cn.bulk_allowed("good", "fetch")


def test_no_canary_no_bulk(cn):
    assert not cn.bulk_allowed("never-canaried", "fetch")


def test_latest_verdict_wins(cn):
    cn.judge("flaky", "fetch", items(1000))
    cn.judge("flaky", "fetch", items(1000, bad_every=2))  # later canary: half do not decode
    assert not cn.bulk_allowed("flaky", "fetch")


def test_huge_files_fail_survivors_per_gb(cn):
    big = [dict(i, bytes=5_000_000) for i in items(500)]  # 5 MB/page -> 200 pages/GB
    v = cn.judge("tiffs", "fetch", big)
    assert any("survivors/GB" in f for f in v["fails"])
