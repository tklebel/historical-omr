"""ingest/scans.py proofs, no real network: OAI resumption after a crash, non-open rights skipped and logged, budget
refusal stops cleanly, bulk refused without a passing canary, undecodable image quarantined, robots-disallowed image
never requested, plus the happy path (grey JPEG <= 1500 px with its record) and the allowlist wildcard."""
import os
import importlib
import io
import json
from urllib.parse import parse_qsl, urlsplit
import random
from urllib.parse import parse_qs, urlsplit

import pytest
from PIL import Image

PD = "http://creativecommons.org/publicdomain/mark/1.0/"
CLOSED = "http://rightsstatements.org/vocab/InC/1.0/"
ENDPOINT = "https://digital.slub-dresden.de/oai/"


def image_bytes(seed=0, size=(240, 320), fmt="PNG"):
    rnd = random.Random(seed)
    im = Image.new("RGB", size)
    im.putdata([(rnd.randrange(256),) * 3 for _ in range(size[0] * size[1])])
    out = io.BytesIO()
    im.save(out, fmt)
    return out.getvalue()


def list_xml(ids, token=None):
    hs = "".join(f"<header><identifier>{i}</identifier></header>" for i in ids)
    t = f"<resumptionToken>{token}</resumptionToken>" if token else ""
    return f'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><ListIdentifiers>{hs}{t}</ListIdentifiers></OAI-PMH>'.encode()


def mets_xml(page_urls, rights_text):
    files = "".join(f'<mets:file MIMETYPE="image/jpeg"><mets:FLocat xlink:href="{u}"/></mets:file>' for u in page_urls)
    ac = f'<mods:accessCondition xlink:href="">{rights_text}</mods:accessCondition>' if rights_text else ""
    return (f'<OAI-PMH xmlns="http://www.openarchives.org/OAI/2.0/"><GetRecord><record><metadata>'
            f'<mets:mets xmlns:mets="http://www.loc.gov/METS/" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'xmlns:mods="http://www.loc.gov/mods/v3">{ac}<mets:fileSec><mets:fileGrp USE="DEFAULT">{files}</mets:fileGrp>'
            f'</mets:fileSec></mets:mets></metadata></record></GetRecord></OAI-PMH>').encode()


class Resp:
    def __init__(self, body, status=200, headers=None):
        self.content, self.status_code, self.headers = body, status, headers or {}

    def json(self):
        return json.loads(self.content)


class FakeHTTP:
    """`routes(url) -> bytes | Resp`; every url asked for is kept in .requests."""
    def __init__(self, routes):
        self.routes, self.requests = routes, []

    def get(self, url):
        self.requests.append(url)
        out = self.routes(url)
        return out if isinstance(out, Resp) else Resp(out)


@pytest.fixture
def env(tmp_path, monkeypatch):
    data = tmp_path / "data"
    data.mkdir()
    monkeypatch.setenv("OMR_DATA", str(data))
    monkeypatch.setenv("OMR_FS_MIN_FREE", "0")  # the test disk is 97% full
    mods = {}
    for name in ("store", "budget", "canary", "polite"):
        mods[name] = importlib.reload(importlib.import_module(f"ingest.{name}"))
    sc = importlib.import_module("ingest.scans")
    return sc, mods, data


def slub(sc):
    return sc.Lib("slub-oai")


def query(url):
    return {k: v[0] for k, v in parse_qs(urlsplit(url).query).items()}


def mets_site(items, pages_per_item=3):
    """items: {oai_id: rights_text|None}. Pages are noise PNGs served under https://digital.slub-dresden.de/img/<id>/<n>."""
    def routes(url):
        if "/img/" in url:
            return image_bytes(seed=hash(url) % 10_000)
        q = query(url)
        if q.get("verb") == "GetRecord":
            i = q["identifier"]
            return mets_xml([f"https://digital.slub-dresden.de/img/{i}/{n}" for n in range(pages_per_item)], items[i])
        raise AssertionError(url)
    return routes


# ---- the five proofs the brief asks for ----------------------------------------------------------------------------
def test_oai_resumes_after_a_crash_without_repeating_or_duplicating(env):
    sc, _, _ = env
    lib, crash = slub(sc), {"on": True}

    def routes(url):
        q = query(url)
        if "resumptionToken" not in q:
            return list_xml(["a", "b"], "T1")
        if q["resumptionToken"] == "T1":
            if crash["on"]:
                raise ConnectionError("network died")
            return list_xml(["c", "d"], "T2")
        return list_xml(["e"])
    http = FakeHTTP(routes)
    with pytest.raises(ConnectionError):
        sc.enumerate_items(http, lib)
    assert [r["id"] for r in sc.read_items(lib)] == ["a", "b"]
    crash["on"], http.requests[:] = False, []
    assert sc.enumerate_items(http, lib) == 5
    assert [r["id"] for r in sc.read_items(lib)] == list("abcde")
    assert not any("resumptionToken" not in query(u) for u in http.requests), "restarted from page 1"
    assert [query(u).get("resumptionToken") for u in http.requests] == ["T1", "T2"]
    assert sc.enumerate_items(http, lib) == 5 and len(http.requests) == 2, "a finished enumeration must not ask again"


def test_closed_item_is_skipped_and_logged_and_its_pages_never_fetched(env):
    sc, mods, _ = env
    lib = slub(sc)
    http = FakeHTTP(mets_site({"open1": f"Public Domain Mark 1.0 {PD}", "shut1": f"In Copyright {CLOSED}", "nolicence": None}))
    rows = [{"id": i} for i in ("open1", "shut1", "nolicence")]
    out = sc.run(http, lib, rows)
    assert (out["done"], out["skipped"], out["failed"], out["stopped"]) == (2, 1, 0, None)
    latest = mods["store"].Ledger("scans_items_slub-oai").latest()
    assert latest["shut1"]["status"] == "skipped" and CLOSED in latest["shut1"]["rights"] and latest["shut1"]["error"] == "rights not open"
    assert latest["nolicence"]["status"] == "done" and latest["nolicence"]["rights"] == "rights unknown"
    assert latest["open1"]["rights"] == f"Public Domain Mark 1.0 {PD}"
    assert not [u for u in http.requests if "/img/shut1/" in u]


def test_budget_refusal_stops_cleanly_with_no_partial_file(env, monkeypatch, tmp_path):
    sc, mods, data = env
    monkeypatch.setenv("OMR_BUDGET_BYTES", str(7_000_000))   # 80% = 5.6 MB: one 3-page item reserves 6 MB, so it is refused at once
    importlib.reload(mods["budget"])
    lib = slub(sc)
    http = FakeHTTP(mets_site({"i1": PD, "i2": PD}))
    out = sc.run(http, lib, [{"id": "i1"}, {"id": "i2"}])
    assert out["stopped"].startswith("budget refused") and out["done"] == 0
    assert not (data / "store").exists() or not [p for p in (data / "store").rglob("*") if p.is_file()]
    assert not [u for u in http.requests if "/img/" in u], "pages were fetched without a reservation"
    assert not list(data.rglob(".*tmp")) and not (data / "quarantine").exists()
    assert not [i for i in mods["store"].Ledger("scans_items_slub-oai").latest()], "a refused item must stay unrecorded so a re-run takes it"
    assert (data / "budget" / "PAUSED").exists()


def test_bulk_refused_without_passed_canary(env):
    sc, mods, _ = env
    lib = slub(sc)
    http = FakeHTTP(lambda url: pytest.fail("bulk touched the network without a canary"))
    with pytest.raises(sc.BulkRefused):
        sc.run_bulk(http, lib)
    assert http.requests == []
    mods["canary"].judge_measured("slub-oai", "other-stage", {"n": 1000, "decode_rate": 1, "duplicate_rate": 0, "checker_pass_rate": None,
                                                              "survivors_per_gb": 5000, "seconds_per_item": 1})
    with pytest.raises(sc.BulkRefused):   # a pass for another stage does not count
        sc.run_bulk(http, lib)
    mods["canary"].judge_measured("slub-oai", "scans", {"n": 1000, "decode_rate": 0.2, "duplicate_rate": 0, "checker_pass_rate": None,
                                                        "survivors_per_gb": 5000, "seconds_per_item": 1})
    with pytest.raises(sc.BulkRefused):   # latest verdict is a FAIL
        sc.run_bulk(http, lib)


def test_bulk_runs_after_a_passing_canary(env):
    sc, mods, _ = env
    lib = slub(sc)
    mods["canary"].judge_measured("slub-oai", "scans", {"n": 1000, "decode_rate": 1, "duplicate_rate": 0, "checker_pass_rate": None,
                                                        "survivors_per_gb": 5000, "seconds_per_item": 1})

    def routes(url):
        return list_xml(["x1"]) if "ListIdentifiers" in url else mets_site({"x1": PD})(url)
    out = sc.run_bulk(FakeHTTP(routes), lib, max_items=5)
    assert out["summary"]["items_kept"] == 1 and out["summary"]["pages_stored"] == 3


def test_undecodable_image_is_quarantined_not_stored(env):
    sc, mods, data = env
    lib = slub(sc)
    bad = b"\xff\xd8\xff\xe0" + b"this is not a jpeg" * 20

    def routes(url):
        return bad if url.endswith("/1") else mets_site({"i": PD})(url)
    http = FakeHTTP(routes)
    out = sc.run(http, lib, [{"id": "i"}])
    pages = mods["store"].Ledger("scans_pages_slub-oai").latest()
    assert pages["i#0001"]["status"] == "failed" and "does not decode" in pages["i#0001"]["error"]
    assert pages["i#0000"]["status"] == "done" and pages["i#0002"]["status"] == "done"
    stored = {p.name for p in (data / "store").rglob("*") if p.is_file() and not p.name.endswith(".json")}
    quarantined = [p for p in (data / "quarantine").rglob("*") if p.is_file() and not p.name.endswith(".json")]
    assert len(quarantined) == 1 and quarantined[0].read_bytes() == bad and quarantined[0].name not in stored
    assert len(stored) == 2 and (out["done"], out["failed"]) == (0, 1)   # a partly stored item is failed, so a re-run takes only its missing page


class FakeSession:
    def __init__(self, files):
        self.files, self.requests, self.headers = files, [], {}

    def get(self, url, timeout=None, allow_redirects=True, **kw):
        self.requests.append(url)
        body = self.files.get(urlsplit(url).path)
        if body is None:
            return Resp(b"", 404)
        return Resp(body, 200, {"Content-Type": "image/png" if url.endswith(".png") else "text/plain"})


def test_robots_disallowed_image_is_never_requested(env, tmp_path, monkeypatch):
    sc, mods, _ = env
    polite = mods["polite"]
    allow = tmp_path / "allow.txt"
    allow.write_text("digital.slub-dresden.de\n")
    monkeypatch.setattr(polite, "ALLOWLIST", allow)
    monkeypatch.setattr(polite, "_ROBOTS", {})
    sess = FakeSession({"/robots.txt": b"User-agent: *\nDisallow: /img/secret/\n",
                        "/img/open/0": image_bytes(1), "/img/secret/0": image_bytes(2)})
    p = polite.Polite(min_interval_s=0)
    p.session = sess
    lib = slub(sc)

    def mets_for(i):
        return Resp(mets_xml([f"https://digital.slub-dresden.de/img/{i}/0"], PD))
    meta = {"open": mets_for("open"), "secret": mets_for("secret")}
    real_get = p.get

    class Http:   # metadata comes from the stub, images go through the real Polite on the fake session
        def get(self, url):
            if "verb=GetRecord" in url:
                return meta[query(url)["identifier"]]
            return real_get(url)
    out = sc.run(Http(), lib, [{"id": "open"}, {"id": "secret"}])
    assert "https://digital.slub-dresden.de/img/secret/0" not in sess.requests
    assert "https://digital.slub-dresden.de/img/open/0" in sess.requests
    pages = mods["store"].Ledger("scans_pages_slub-oai").latest()
    assert pages["open#0000"]["status"] == "done" and pages["secret#0000"]["status"] == "failed"
    assert "robots" in pages["secret#0000"]["error"] and out["done"] == 1 and out["failed"] == 1


# ---- the rest ------------------------------------------------------------------------------------------------------
def test_page_is_grey_jpeg_with_long_side_1500_and_a_full_record(env):
    sc, mods, _ = env
    lib = slub(sc)
    big = image_bytes(3, size=(1800, 3000), fmt="PNG")
    http = FakeHTTP(lambda url: big if "/img/" in url else mets_site({"i": PD}, pages_per_item=1)(url))
    sc.run(http, lib, [{"id": "i"}])
    row = mods["store"].Ledger("scans_pages_slub-oai").latest()["i#0000"]
    meta = json.loads(mods["store"].path_for(row["sha"]).with_name(row["sha"] + ".json").read_text())
    im = Image.open(mods["store"].path_for(row["sha"]))
    assert im.format == "JPEG" and im.mode == "L" and max(im.size) == 1500
    assert {"library", "item_id", "page_index", "manifest_url", "image_url", "rights"} <= meta.keys()
    assert (meta["library"], meta["item_id"], meta["page_index"]) == ("slub-oai", "i", 0)


def test_canary_judges_pages_and_a_pass_unlocks_bulk(env):
    sc, mods, _ = env
    lib = slub(sc)
    ids = [f"id{n:02d}" for n in range(25)]

    def routes(url):
        if "ListIdentifiers" in url:
            return list_xml(ids)
        return mets_site({i: PD for i in ids}, pages_per_item=11)(url)
    out = sc.run_canary(FakeHTTP(routes), lib)
    assert out["summary"]["items_considered"] == 20 and out["summary"]["pages_stored"] == 220
    assert out["verdict"]["verdict"] == "PASS" and mods["canary"].bulk_allowed("slub-oai", "scans")


def test_rights_classifier():
    sc = importlib.import_module("ingest.scans")
    assert sc.classify_rights("Public Domain Mark 1.0 http://creativecommons.org/publicdomain/mark/1.0/") == "open"
    assert sc.classify_rights("http://creativecommons.org/licenses/by-sa/4.0/") == "open"
    assert sc.classify_rights("NOT_IN_COPYRIGHT") == "open"
    assert sc.classify_rights("http://creativecommons.org/licenses/by-nc-nd/4.0/") == "closed"   # no derivatives
    # non-commercial is fine for non-commercial research (DECISIONS 2026-10-11); the licence is kept on every page
    assert sc.classify_rights("CC BY-NC-SA 3.0 https://creativecommons.org/licenses/by-nc-sa/3.0/ | cc-by-nc-sa") == "open"
    assert sc.classify_rights("https://creativecommons.org/licenses/by-nc/4.0/") == "open"
    assert sc.classify_rights("https://creativecommons.org/licenses/by-nd/4.0/") == "closed"
    assert sc.classify_rights("In Copyright http://rightsstatements.org/vocab/InC/1.0/") == "closed"
    assert sc.classify_rights("license=copyrighted; isPublicDomain=False") == "closed"
    assert sc.classify_rights("license=publicdomain; accessAllowedFrom=NORWAY; restricted-access") == "closed"
    assert sc.classify_rights("some rights field nobody recognises") == "closed"
    assert sc.classify_rights("") == "unknown" and sc.classify_rights(None) == "unknown"


def test_allowlist_wildcard_matches_subdomains_only(env, tmp_path, monkeypatch):
    polite = env[1]["polite"]
    f = tmp_path / "a.txt"
    f.write_text("*.us.archive.org  # nodes\narchive.org\n")
    monkeypatch.setattr(polite, "ALLOWLIST", f)
    hosts = polite.allowed_hosts()
    assert "ia801508.us.archive.org" in hosts and "archive.org" in hosts
    assert "us.archive.org" not in hosts and "evilus.archive.org" not in hosts and "ia1.eu.archive.org" not in hosts


def test_internet_archive_json_path_keeps_licensed_skips_unlicensed_and_survives_a_503(env):
    sc, mods, _ = env
    lib = sc.Lib("internet_archive")
    meta = {"pd": {"licenseurl": "http://creativecommons.org/licenses/publicdomain/", "imagecount": 2},
            "nolic": {"imagecount": 2}, "nc": {"licenseurl": "https://creativecommons.org/licenses/by-nc/4.0/", "imagecount": 2},
            "noimg": {"licenseurl": "http://creativecommons.org/licenses/publicdomain/"},
            "unk": {"licenseurl": "http://creativecommons.org/licenses/publicdomain/"}}

    def routes(url):
        if "/services/search/v1/scrape" in url:
            return json.dumps({"items": [{"identifier": i} for i in [*meta, "down"]], "count": 6, "total": 6}).encode()
        if url.endswith("/metadata/down"):
            return Resp(b"", 503)
        if "/metadata/" in url:
            i = url.split("/")[-1]
            return json.dumps({"metadata": meta[i], "files": [{"format": "Single Page Processed JP2 ZIP"}] if i == "unk" else []}).encode()
        if "/download/unk/page/n" in url:   # an item with no imagecount: 3 pages, then the server wraps round to page 0 (as archive.org does)
            return image_bytes(100 + int(url.split("/page/n")[1].split("_")[0]) % 3)
        return image_bytes(len(url))
    http = FakeHTTP(routes)
    assert sc.enumerate_items(http, lib) == 6
    out = sc.run(http, lib, sc.read_items(lib))
    assert (out["done"], out["skipped"], out["failed"]) == (3, 2, 1)
    items = mods["store"].Ledger("scans_items_internet_archive").latest()
    assert items["nolic"]["error"].startswith("rights field missing") and items["nc"]["status"] == "done"
    assert "503" in items["down"]["error"] and items["pd"]["pages"] == 2 and items["unk"]["pages"] == 3
    assert [u for u in http.requests if "/download/pd/page/" in u] == [f"https://archive.org/download/pd/page/n{i}_w1500.jpg" for i in (0, 1)]


def test_internet_archive_listing_follows_the_scrape_cursor_past_the_10000_result_search_cap(env):
    sc, _, _ = env
    lib = sc.Lib("internet_archive")
    pages = {None: (["a", "b"], "c1"), "c1": (["c"], None)}

    def routes(url):
        assert "/services/search/v1/scrape" in url, url   # advancedsearch.php stops at 10,000 results
        cursor = dict(parse_qsl(urlsplit(url).query)).get("cursor")
        ids, nxt = pages[cursor]
        return json.dumps({"items": [{"identifier": i} for i in ids], "count": len(ids), "total": 3,
                           **({"cursor": nxt} if nxt else {})}).encode()
    http = FakeHTTP(routes)
    assert sc.enumerate_items(http, lib) == 3
    assert len(http.requests) == 2 and "cursor=c1" in http.requests[1]


def test_anti_bot_challenge_pages_stop_the_run_after_three_and_are_not_stored(env):
    sc, mods, data = env
    lib = slub(sc)
    wall = b"<!doctype html><html><head><title>Making sure you're not a bot!</title></head></html>"

    def routes(url):
        return Resp(wall, 200, {"Content-Type": "text/html"}) if "/img/" in url else mets_site({"i": PD}, pages_per_item=10)(url)
    http = FakeHTTP(routes)
    out = sc.run(http, lib, [{"id": "i"}, {"id": "j"}])
    assert out["stopped"].startswith("host tripped") and "anti-bot" in out["stopped"]
    assert len([u for u in http.requests if "/img/" in u]) == 3 and not [u for u in http.requests if "GetRecord" in u and "=j" in u]
    assert not (data / "store").exists() or not [p for p in (data / "store").rglob("*") if p.is_file()]
    assert not (data / "quarantine").exists()


def test_challenge_page_instead_of_metadata_stops_the_run(env):
    sc, mods, _ = env
    lib = slub(sc)
    wall = Resp(b"<!doctype html><html><title>Making sure you're not a bot!</title></html>", 200, {"Content-Type": "text/html"})
    http = FakeHTTP(lambda url: wall)
    out = sc.run(http, lib, [{"id": "i"}, {"id": "j"}])
    assert "anti-bot" in out["stopped"] and len(http.requests) == 1
    assert not mods["store"].Ledger("scans_items_slub-oai").latest()


def test_canary_that_stopped_early_is_not_judged(env):
    sc, mods, data = env
    lib = slub(sc)
    wall = Resp(b"<!doctype html><html></html>", 200, {"Content-Type": "text/html"})
    http = FakeHTTP(lambda url: list_xml(["a", "b"]) if "ListIdentifiers" in url else wall)
    out = sc.run_canary(http, lib)
    assert out["verdict"] is None and out["run"]["stopped"]
    assert not (data / "canary" / "verdicts.jsonl").exists() and not mods["canary"].bulk_allowed("slub-oai", "scans")


def test_an_item_skipped_under_an_older_rights_rule_is_judged_again():
    """dilibri's 20 CC BY-NC-SA items stayed skipped after NC became usable, because a skip was final."""
    sc = importlib.import_module("ingest.scans")
    nc = "CC BY-NC-SA 3.0 https://creativecommons.org/licenses/by-nc-sa/3.0/ | cc-by-nc-sa"
    latest = {"a": {"status": "skipped", "error": "rights not open", "rights": nc},
              "b": {"status": "skipped", "error": "rights not open", "rights": "In Copyright http://rightsstatements.org/vocab/InC/1.0/"},
              "c": {"status": "done"}, "d": {"status": "failed", "error": "503"},
              "e": {"status": "skipped", "error": "item is dark or access-restricted"}}
    assert sc.finished_items(latest) == {"b", "c", "e"}


# ---- BSB / MDZ and MZK Kramerius (2026-10-11) ---------------------------------------------------------------------
MDZ_IIIF = "https://api.digitale-sammlungen.de/iiif"


def mdz_manifest(bsb_id, license_url, n_pages):
    canvases = [{"images": [{"resource": {"@id": f"{MDZ_IIIF}/image/v2/{bsb_id}_{n:05d}/full/full/0/default.jpg",
                                          "service": {"@id": f"{MDZ_IIIF}/image/v2/{bsb_id}_{n:05d}"}}}]} for n in range(1, n_pages + 1)]
    return json.dumps({"license": license_url, "sequences": [{"canvases": canvases}]}).encode()


def test_bsb_mdz_search_resumes_closed_manifest_skipped_and_gray_image_urls(env):
    sc, mods, _ = env
    lib, crash = sc.Lib("bsb_mdz"), {"on": True}
    shelf = {0: ["bsb1", "bsb2"], 1: ["bsb3"]}      # two search pages of 2 + 1 items; the yaml's pageSize 100 is overridden here
    lib.params["pageSize"] = 2

    def routes(url):
        if "/api/search" in url:
            q = query(url)
            assert q["filter"] == 'type_content:"score"' and q["sortField"] == "scanDate" and q["sortOrder"] == "asc"
            if int(q["startPage"]) == 1 and crash["on"]:
                raise ConnectionError("network died")
            return json.dumps({"numTotal": 3, "docs": [{"id": i, "title": f"t {i}"} for i in shelf[int(q["startPage"])]]}).encode()
        if url.endswith("/manifest"):
            i = url.split("/")[-2]
            return mdz_manifest(i, "https://rightsstatements.org/vocab/InC/1.0/" if i == "bsb2" else "https://rightsstatements.org/vocab/NoC-NC/1.0/", 2)
        return image_bytes(len(url))
    http = FakeHTTP(routes)
    with pytest.raises(ConnectionError):
        sc.enumerate_items(http, lib)
    assert [r["id"] for r in sc.read_items(lib)] == ["bsb1", "bsb2"]
    crash["on"], http.requests[:] = False, []
    assert sc.enumerate_items(http, lib) == 3
    assert [query(u)["startPage"] for u in http.requests] == ["1"], "resume must ask only for the page after the saved one"
    http.requests[:] = []
    out = sc.run(http, lib, sc.read_items(lib))
    assert (out["done"], out["skipped"], out["failed"]) == (2, 1, 0)
    assert mods["store"].Ledger("scans_items_bsb_mdz").latest()["bsb2"]["rights"] == "https://rightsstatements.org/vocab/InC/1.0/"
    assert not [u for u in http.requests if "bsb2_" in u], "pages of a closed item must never be requested"
    assert [u for u in http.requests if "/image/" in u and "bsb1_" in u] == [
        f"{MDZ_IIIF}/image/v2/bsb1_{n:05d}/full/!1500,1500/0/gray.jpg" for n in (1, 2)]


MZK_API = "https://api.kramerius.mzk.cz/search/api/client/v7.0/search"


def test_mzk_kramerius_search_resumes_private_item_skipped_and_iiif_urls(env):
    sc, mods, _ = env
    lib, crash = sc.Lib("mzk-kramerius"), {"on": True}
    lib.params["rows"] = 2
    docs = [{"pid": "uuid:a", "accessibility": "public", "licenses": ["public"]},
            {"pid": "uuid:b", "accessibility": "private", "licenses": ["dnnt"]},
            {"pid": "uuid:c", "accessibility": "public", "licenses": ["public"]}]

    def routes(url):
        if "/search/iiif/" in url:
            return image_bytes(len(url))
        assert url.startswith(MZK_API)
        q = query(url)
        if "own_parent.pid" in q["q"]:     # the pages of one item; its second page is not public and must not be fetched
            pid = q["q"].split('"')[1]
            return json.dumps({"response": {"docs": [{"pid": f"{pid}-p1", "accessibility": "public"}, {"pid": f"{pid}-p2", "accessibility": "private"},
                                                     {"pid": f"{pid}-p3", "accessibility": "public"}]}}).encode()
        assert q["q"] == "model:sheetmusic AND accessibility:public"
        start = int(q["start"])
        if start == 2 and crash["on"]:
            raise ConnectionError("network died")
        return json.dumps({"response": {"numFound": 3, "docs": docs[start:start + 2]}}).encode()
    http = FakeHTTP(routes)
    with pytest.raises(ConnectionError):
        sc.enumerate_items(http, lib)
    assert [r["id"] for r in sc.read_items(lib)] == ["uuid:a", "uuid:b"]
    crash["on"], http.requests[:] = False, []
    assert sc.enumerate_items(http, lib) == 3
    assert [query(u)["start"] for u in http.requests] == ["2"], "resume must continue at the saved offset"
    http.requests[:] = []
    out = sc.run(http, lib, sc.read_items(lib))
    assert (out["done"], out["skipped"], out["failed"]) == (2, 1, 0)
    items = mods["store"].Ledger("scans_items_mzk-kramerius").latest()
    assert items["uuid:b"]["status"] == "skipped" and items["uuid:b"]["rights"] == "accessibility:private; licenses:dnnt"
    assert items["uuid:a"]["rights"] == "accessibility:public; licenses:public"
    assert not [u for u in http.requests if "uuid:b" in u], "a private item must cost no request at all"
    assert [u for u in http.requests if "/search/iiif/" in u and "uuid:a" in u] == [
        f"https://api.kramerius.mzk.cz/search/iiif/uuid:a-p{n}/full/!1500,1500/0/default.jpg" for n in (1, 3)]


def test_iiif3_page_smaller_than_1500_px_is_asked_for_at_its_own_size(env):
    """MZK (IIIF 3) answers 400 "upscaling should be prefixed with ^" to !1500,1500 for a page under 1500 px;
    1,950 MZK pages failed this way by 2026-10-12. The page is then asked for at max, and nothing is upscaled."""
    sc, _, _ = env
    small = "https://iiif.example/uuid:p/full/!1500,1500/0/default.jpg"

    def routes(url):
        if "/full/!" in url:
            return Resp(b"IIIF: upscaling should be prefixed with ^", status=400)
        if "/full/max/" in url:
            return b"JPEGBYTES"
        return Resp(b"not found", status=404)

    http = FakeHTTP(routes)
    assert sc.fetch_page(http, small) == b"JPEGBYTES"
    assert http.requests == [small, "https://iiif.example/uuid:p/full/max/0/default.jpg"]
    other = FakeHTTP(lambda u: Resp(b"bad request", status=400))   # any other 400 still fails, with one request
    with pytest.raises(sc.PageError, match="http 400"):
        sc.fetch_page(other, small)
    assert len(other.requests) == 1


def test_stall_is_declared_only_when_no_ledger_has_been_written_for_the_whole_window(env, tmp_path):
    sc, _, _ = env
    a, b = tmp_path / "items.jsonl", tmp_path / "pages.jsonl"
    a.write_text("x\n")
    b.write_text("y\n")
    os.utime(a, (1000, 1000))
    os.utime(b, (1000, 1000))
    assert not sc.stalled([a, b], now=1000 + 1799, stall_s=1800)
    assert sc.stalled([a, b], now=1000 + 1801, stall_s=1800)
    os.utime(b, (2700, 2700))   # one ledger written recently is enough
    assert not sc.stalled([a, b], now=2801, stall_s=1800)
    assert sc.stalled([tmp_path / "missing.jsonl"], now=10_000, stall_s=1800)
