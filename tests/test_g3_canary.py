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


# ---- gate is fixed, not a caller argument ----------------------------------------------------------
def test_caller_cannot_pass_a_gate(cn):
    with pytest.raises(TypeError):
        cn.judge("x", "fetch", items(1000, dup_every=10), gate={**cn.GATE, "max_duplicate_rate": 1.0})


def test_pass_under_a_looser_gate_is_not_bulk_allowed(cn, monkeypatch):
    monkeypatch.setattr(cn, "GATE", {**cn.GATE, "max_duplicate_rate": 0.99, "min_survivors_per_gb": 0})
    assert cn.judge("loose", "fetch", items(1000, dup_every=10))["verdict"] == "PASS"
    monkeypatch.undo()
    assert not cn.bulk_allowed("loose", "fetch")  # PASS was earned under a different gate


def test_verdict_stores_gate_hash(cn):
    v = cn.judge("h", "fetch", items(1000))
    assert v["gate_hash"] == cn.gate_hash() and v["gate"] == cn.GATE
    assert cn.bulk_allowed("h", "fetch")


# ---- each threshold individually bites -------------------------------------------------------------
def test_too_few_items_blocks(cn):
    v = cn.judge("small", "fetch", items(cn.GATE["min_items"] - 1))
    assert v["verdict"] == "FAIL" and any("only" in f for f in v["fails"])
    assert not cn.bulk_allowed("small", "fetch")


def test_low_checker_pass_rate_blocks(cn):
    its = [dict(i, checker_pass=(k % 4 == 0)) for k, i in enumerate(items(1000))]  # 25% pass
    v = cn.judge("badcheck", "fetch", its)
    assert v["verdict"] == "FAIL" and any("checker" in f for f in v["fails"])
    assert not cn.bulk_allowed("badcheck", "fetch")


def test_slow_items_block(cn):
    v = cn.judge("slow", "fetch", [dict(i, seconds=20.0) for i in items(1000)])
    assert v["verdict"] == "FAIL" and any("s/item" in f for f in v["fails"])
    assert not cn.bulk_allowed("slow", "fetch")


# ---- numbers from a G1 ledger + sidecars -----------------------------------------------------------
def test_measure_from_ledger(cn, tmp_path, monkeypatch):
    import ingest.store as st
    st = importlib.reload(st)
    led = st.Ledger("fetch")
    meta = {}
    for k in range(10):
        item = f"it{k}"
        if k < 8:
            sha = st.put(_png(k), {"source": "t"}, "png")
            led.record(item, "done", source="t", seconds=2.0)
            meta[item] = {"sha": sha, "checker_pass": k != 0}
        else:
            led.record(item, "failed", "bad", source="t")
            meta[item] = {"seconds": 2.0}
    meta["it7"]["sha"] = meta["it6"]["sha"] = meta["it5"]["sha"]  # three copies of one image
    m = cn.measure_from_ledger(led, meta)
    assert m["n"] == 10 and m["decode_rate"] == 0.8
    assert m["duplicate_rate"] == pytest.approx(1 - 6 / 8)  # keys: it0-4 distinct + one shared
    assert m["checker_pass_rate"] == pytest.approx(7 / 8)
    assert m["seconds_per_item"] == pytest.approx(2.0)
    assert m["survivors_per_gb"] > 0  # bytes came from the stored sidecars


def _png(k):
    import io
    from PIL import Image
    b = io.BytesIO()
    Image.new("RGB", (8, 8), (k * 20 % 256, k // 13 * 40, 0)).save(b, "PNG")
    return b.getvalue()


# ---- round-2 audit: B2 canary measured through run_stage, near-duplicates ---------------------------
def test_measure_from_run_stage_ledger_matches_ground_truth(cn, tmp_path, monkeypatch):
    """B2: ~50 real PNGs through store.run_stage (10 byte-identical copies, 2 bad files), then the canary
    reads only the ledger and the store. Compare with numbers computed straight from the inputs."""
    import time
    import ingest.store as st
    st = importlib.reload(st)
    cn = importlib.reload(importlib.import_module("ingest.canary"))
    images = {}
    for k in range(52):
        if k >= 50:
            images[f"it{k:02d}"] = b"<html><body>403</body></html>"
        else:
            images[f"it{k:02d}"] = _png(k if k < 40 else k - 40)  # it40..it49 copy it00..it09
    items = {i: {"source": "t"} for i in images}

    def fn(item, meta):
        time.sleep(0.01)
        return st.put(images[item], meta, "png")
    st.run_stage(st.Ledger("fetch"), items, fn)
    good = [images[i] for i in images if not images[i].startswith(b"<html")]
    m = cn.measure_from_ledger(st.Ledger("fetch"), {i: {} for i in images})
    assert m["n"] == 52 and m["decode_rate"] == pytest.approx(50 / 52)
    assert m["duplicate_rate"] == pytest.approx(1 - 40 / 50)
    assert m["survivors_per_gb"] == pytest.approx(40 / (sum(len(b) for b in good) / 1e9))
    rows = st.Ledger("fetch").latest().values()
    assert all(r["seconds"] >= 0.0 for r in rows)
    assert m["seconds_per_item"] == pytest.approx(sum(r["seconds"] for r in rows) / 52)
    assert m["seconds_per_item"] >= 0.01 * 50 / 52


def test_done_item_without_sha_is_an_error_not_a_vacuous_pass(cn, monkeypatch):
    import ingest.store as st
    st = importlib.reload(st)
    cn = importlib.reload(importlib.import_module("ingest.canary"))
    led = st.Ledger("fetch")
    led.record("a", "done")
    with pytest.raises(ValueError, match="sha"):
        cn.measure_from_ledger(led, {"a": {}})


def test_near_duplicates_by_phash_cluster_count_as_duplicates(cn):
    its = [dict(i, phash_cluster=f"c{k // 10}") for k, i in enumerate(items(1000))]  # distinct sha, 100 clusters
    m = cn.measure(its)
    assert m["duplicate_rate"] == pytest.approx(0.9)
    v = cn.judge("nearcopies", "fetch", its)
    assert v["verdict"] == "FAIL" and any("duplicate" in f for f in v["fails"])


def test_docstring_tells_adapters_to_call_bulk_allowed(cn):
    assert "bulk_allowed" in cn.__doc__ and "must call" in cn.__doc__


def test_pages_failing_the_checker_are_not_survivors(cn):
    """M11: 600 distinct decoded pages, 500 fail the checker -> only 100 survive."""
    its = [dict(i, checker_pass=(k < 100)) for k, i in enumerate(items(600))]
    m = cn.measure(its)
    assert m["survivors_per_gb"] == pytest.approx(100 / (600 * 150_000 / 1e9))


def test_pass_for_one_stage_does_not_unlock_another(cn):
    """M12: same source, different stage."""
    assert cn.judge("src", "fetch", items(1000))["verdict"] == "PASS"
    assert cn.bulk_allowed("src", "fetch")
    assert not cn.bulk_allowed("src", "ocr")
