"""firewall/embed_check.py: the chunked nearest search agrees with a plain argmax, and a cache shard round-trips."""
import importlib

import numpy as np


def test_nearest_matches_plain_argmax():
    from firewall import embed_check as ec
    rnd = np.random.default_rng(0)
    pool = rnd.normal(size=(50, 16)).astype(np.float16)
    ev = rnd.normal(size=(9, 16)).astype(np.float32)
    best, arg = ec.nearest(pool, ev, chunk=7)
    full = pool.astype(np.float32) @ ev.T
    assert np.allclose(best, full.max(1)) and (arg == full.argmax(1)).all()


def test_cache_shards_round_trip(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    importlib.reload(importlib.import_module("ingest.store"))
    ec = importlib.reload(importlib.import_module("firewall.embed_check"))
    v = np.arange(4, dtype=np.float16)
    ec.save_shard([("a", v), ("b", v + 1)])
    ec.save_shard([("c", v + 2)])
    got = ec.load_cache()
    assert sorted(got) == ["a", "b", "c"] and (got["c"] == v + 2).all() and (got["a"] == v).all()
