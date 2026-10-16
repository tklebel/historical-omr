"""G6 at pool build: a book named in excluded_source_items.txt never reaches the scan pool, a PDMX row of an eval
work never reaches the PDMX pool, and a pool that would still hold either is refused before anything is written."""
import csv
import importlib
import json

import pytest


@pytest.fixture
def env(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("OMR_DATA", str(data))
    store = importlib.reload(importlib.import_module("ingest.store"))
    pool = importlib.reload(importlib.import_module("firewall.pool"))
    excl = tmp_path / "excluded.txt"
    excl.write_text("# books holding an eval page\nmzk:uuid:TEST-BOOK\n")
    works = tmp_path / "eval_works.jsonl"
    works.write_text(json.dumps({"eval_set": "s", "page_id": "p000", "composer": "Anton Webern",
                                 "firewall_title": "5 Lieder aus Der siebente Ring, Op. 3"}) + "\n")
    monkeypatch.setattr(pool, "EXCLUDED", excl)
    monkeypatch.setattr(pool, "EVAL_WORKS", works)
    monkeypatch.setattr(pool, "CALIBRATION_WORKS", tmp_path / "calibration_works.jsonl")
    monkeypatch.setattr(pool, "ROOT", tmp_path)
    return store, pool, data


def page(store, lib, item, idx, status="done"):
    store.Ledger(f"scans_pages_{lib}").record(f"{item}#{idx:04d}", status, library=lib, item_id=item,
                                               page_index=idx, sha=f"{item}-{idx}")


def test_scan_pool_drops_every_page_of_an_excluded_book_and_keeps_the_rest(env):
    store, pool, data = env
    for i in range(3):
        page(store, "mzk-kramerius", "uuid:TEST-BOOK", i)
        page(store, "mzk-kramerius", "uuid:OTHER", i)
    page(store, "bsb_mdz", "bsb001", 0)
    page(store, "bsb_mdz", "bsb001", 1, status="failed")
    path = pool.build("scans")
    rows = [json.loads(line) for line in path.read_text().splitlines()]
    assert {(r["library"], r["item_id"]) for r in rows} == {("mzk-kramerius", "uuid:OTHER"), ("bsb_mdz", "bsb001")}
    assert len(rows) == 4
    summary = json.loads((data / "pools" / "scans.summary.json").read_text())
    assert summary["dropped"] == {"mzk-kramerius: excluded source item": 3}


def test_a_typo_in_an_excluded_prefix_is_refused_not_silently_ignored(env, tmp_path):
    store, pool, _ = env
    page(store, "mzk-kramerius", "uuid:OTHER", 0)
    pool.EXCLUDED.write_text("mzkk:uuid:TEST-BOOK\n")
    with pytest.raises(ValueError, match="no scan ledger"):
        pool.build("scans")


def test_scan_pool_that_still_holds_an_excluded_book_is_not_written(env, monkeypatch):
    store, pool, data = env
    page(store, "mzk-kramerius", "uuid:TEST-BOOK", 0)
    monkeypatch.setattr(pool, "source_key", lambda lib, item: item)   # the filter stops matching
    with pytest.raises(RuntimeError, match="nothing written"):
        pool.build("scans")
    assert not (data / "pools" / "scans.jsonl").exists()


def pdmx_csv(path, rows):
    cols = ["path", "mxl", "license", "title", "song_name", "composer_name", "artist_name"]
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols)
        w.writeheader()
        for r in rows:
            w.writerow({c: r.get(c, "") for c in cols})
    return path


def test_pdmx_pool_drops_a_row_of_an_eval_work_and_keeps_other_works(env, tmp_path):
    _, pool, data = env
    src = pdmx_csv(tmp_path / "PDMX.csv", [
        {"path": "a", "title": "Dies ist ein Lied, 5 Lieder aus Der siebente Ring Op. 3", "composer_name": "Webern"},
        {"path": "b", "title": "Ich hab im Traum geweinet, Op. 48 No. 7", "composer_name": "Robert Schumann"},
    ])
    path = pool.build("pdmx", src)
    assert [json.loads(line)["path"] for line in path.read_text().splitlines()] == ["b"]
    assert json.loads((data / "pools" / "pdmx.summary.json").read_text())["dropped"] == {"pdmx: work of an eval set": 1}


def test_pdmx_pool_that_still_holds_an_eval_work_is_not_written(env, tmp_path, monkeypatch):
    _, pool, data = env
    src = pdmx_csv(tmp_path / "PDMX.csv", [{"path": "a", "title": "5 Lieder aus Der siebente Ring, Op. 3",
                                            "composer_name": "Anton Webern"}])
    real = pool.pdmx_row_keys
    monkeypatch.setattr(pool, "pdmx_pool", lambda p, k: ([{"path": "a", "mxl": "", "license": ""}], {}))
    with pytest.raises(RuntimeError, match="nothing written"):
        pool.build("pdmx", src)
    assert real({"title": "5 Lieder aus Der siebente Ring, Op. 3", "song_name": "", "composer_name": "Anton Webern",
                 "artist_name": ""})
    assert not (data / "pools" / "pdmx.jsonl").exists()


def test_pdmx_pool_drops_a_row_of_a_calibration_work_too(env, tmp_path):
    _, pool, _ = env
    pool.CALIBRATION_WORKS.write_text(json.dumps({"cal_set": "c", "page_id": "c000", "composer": "Robert Schumann",
                                                  "firewall_title": "Dichterliebe, Op. 48"}) + "\n")
    src = pdmx_csv(tmp_path / "PDMX.csv", [
        {"path": "a", "title": "Ich hab im Traum geweinet, Dichterliebe Op. 48 No. 13", "composer_name": "Robert Schumann"},
        {"path": "b", "title": "Moonlight Sonata Op. 27 No. 2", "composer_name": "Beethoven"},
    ])
    path = pool.build("pdmx", src)
    assert [json.loads(line)["path"] for line in path.read_text().splitlines()] == ["b"]
