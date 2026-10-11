"""RISM export discovery: a download whose sha1 differs from the published one is refused and leaves no file;
856$u links are grouped by host, counting distinct source records. The download reserves its Content-Length
(700 MiB when none is sent) and stops the moment it would write past that reservation (issue #11)."""
import gzip
import hashlib

import pytest

XML = b"""<?xml version="1.0"?><collection xmlns="http://www.loc.gov/MARC21/slim">
<record><controlfield tag="001">1</controlfield>
 <datafield tag="856"><subfield code="u">https://digital.slub-dresden.de/a</subfield></datafield>
 <datafield tag="856"><subfield code="u">https://digital.slub-dresden.de/b</subfield></datafield></record>
<record><controlfield tag="001">2</controlfield>
 <datafield tag="856"><subfield code="u">https://www.e-rara.ch/x</subfield></datafield></record>
<record><controlfield tag="001">3</controlfield><datafield tag="856"><subfield code="z">no url</subfield></datafield></record>
</collection>"""


class FakeResp:
    def __init__(self, body=b"", js=None, headers=None, chunk=None):
        self.body, self.js, self.headers, self.chunk = body, js, headers or {}, chunk
        self.served = 0

    def json(self):
        return self.js

    def raise_for_status(self):
        pass

    def iter_content(self, n):
        step = self.chunk or len(self.body) or 1
        for i in range(0, len(self.body), step):
            self.served += step
            yield self.body[i:i + step]

    def close(self):
        pass


@pytest.fixture
def rd(tmp_path, monkeypatch):
    monkeypatch.setenv("OMR_DATA", str(tmp_path))
    monkeypatch.setenv("OMR_BUDGET_BYTES", str(10**14))
    monkeypatch.setenv("OMR_FS_MIN_FREE", "0")
    import importlib
    import ingest.budget, ingest.rism_dump
    importlib.reload(ingest.budget)
    return importlib.reload(ingest.rism_dump)


def serve(rd, monkeypatch, body, sha1, headers=None, chunk=None):
    resp = FakeResp(body, headers=headers, chunk=chunk)

    class P:
        def get(self, url, **kw):
            if url.endswith("files.json"):
                return FakeResp(js=[{"filename": "source-latest.xml.gz", "modified_date": "2026-10-01", "sha1": sha1}])
            return resp
    monkeypatch.setattr(rd, "Polite", P)
    return resp


def reservations(rd, monkeypatch):
    sizes, real = [], rd.budget.reserve
    monkeypatch.setattr(rd.budget, "reserve", lambda what, n: sizes.append(n) or real(what, n))
    return sizes


def test_wrong_sha1_is_refused_and_leaves_nothing(rd, monkeypatch, tmp_path):
    body = gzip.compress(XML)
    serve(rd, monkeypatch, body, "0" * 40)
    with pytest.raises(RuntimeError, match="sha1"):
        rd.fetch()
    assert not list((tmp_path / "raw" / "rism").iterdir())


def test_right_sha1_is_kept_and_hosts_are_grouped(rd, monkeypatch):
    body = gzip.compress(XML)
    serve(rd, monkeypatch, body, hashlib.sha1(body).hexdigest())
    path = rd.fetch()
    rows, counts = rd.hosts(path)
    assert counts == {"records": 3, "records_with_856": 2, "hosts": 2}
    assert {r["host"]: r["sources"] for r in rows} == {"digital.slub-dresden.de": 1, "www.e-rara.ch": 1}


def test_hosts_differing_only_in_case_count_as_one_and_urls_without_host_are_skipped(rd, tmp_path):
    xml = b"""<collection xmlns="http://www.loc.gov/MARC21/slim">
<record><controlfield tag="001">1</controlfield><datafield tag="856"><subfield code="u"> https://Digital.SLUB-Dresden.de/a
</subfield></datafield></record>
<record><controlfield tag="001">2</controlfield><datafield tag="856"><subfield code="u">https://digital.slub-dresden.de/b</subfield></datafield></record>
<record><controlfield tag="001">3</controlfield><datafield tag="856"><subfield code="u">urn:isbn:123</subfield></datafield></record>
</collection>"""
    path = tmp_path / "dump.xml.gz"
    path.write_bytes(gzip.compress(xml))
    rows, counts = rd.hosts(path)
    assert [(r["host"], r["sources"]) for r in rows] == [("digital.slub-dresden.de", 2)] and counts["hosts"] == 1


def test_download_without_length_stops_at_the_default_reservation(rd, monkeypatch, tmp_path):
    monkeypatch.setattr(rd, "DEFAULT_RESERVE", 100, raising=False)
    body = b"x" * 1000
    resp = serve(rd, monkeypatch, body, hashlib.sha1(body).hexdigest(), chunk=10)
    sizes = reservations(rd, monkeypatch)
    with pytest.raises(RuntimeError, match="past its reservation"):
        rd.fetch()
    assert sizes == [100] and resp.served <= 110
    assert not list((tmp_path / "raw" / "rism").iterdir())


def test_download_reserves_its_content_length_and_stops_past_it(rd, monkeypatch, tmp_path):
    body = b"x" * 1000
    resp = serve(rd, monkeypatch, body, hashlib.sha1(body).hexdigest(), headers={"Content-Length": "200"}, chunk=10)
    sizes = reservations(rd, monkeypatch)
    with pytest.raises(RuntimeError, match="past its reservation"):
        rd.fetch()
    assert sizes == [200] and resp.served <= 210
    assert not list((tmp_path / "raw" / "rism").iterdir())


def test_download_reserves_exactly_its_content_length(rd, monkeypatch):
    body = gzip.compress(XML)
    serve(rd, monkeypatch, body, hashlib.sha1(body).hexdigest(), headers={"Content-Length": str(len(body))})
    sizes = reservations(rd, monkeypatch)
    rd.fetch()
    assert sizes == [len(body)]
