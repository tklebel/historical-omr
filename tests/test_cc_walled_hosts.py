import sys, io
from pathlib import Path
import pyarrow as pa, pyarrow.parquet as pq
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ops"))
import cc_walled_hosts as cc


def table(rows):
    return pa.table({"url": [r[0] for r in rows], "url_host_name": [r[1] for r in rows], "url_host_registered_domain": [r[2] for r in rows]})


def test_row_groups_are_pruned_by_domain_statistics_and_hosts_are_matched():
    buf = io.BytesIO()
    w = pq.ParquetWriter(buf, table([("u", "a", "a")]).schema)
    for rows in ([("http://cpdl.org/a", "cpdl.org", "cpdl.org"), ("http://www.cpdl.org/b", "www.cpdl.org", "cpdl.org")],
                 [("http://zzz.com/x", "zzz.com", "zzz.com")], [("http://nope.org/x", "nope.org", "nope.org")]):
        w.write_table(table(rows))
    w.close(); buf.seek(0)
    pf = pq.ParquetFile(buf)
    assert cc.groups_for(pf.metadata, {"cpdl.org"}) == [0]
    got = cc.matching(pf.read_row_groups([0, 1, 2]), ["cpdl.org"])
    assert got.column("url").to_pylist() == ["http://cpdl.org/a", "http://www.cpdl.org/b"]
    assert cc.groups_for(pf.metadata, {"nothere.org"}) == []


def test_no_matching_row_gives_an_empty_table_not_an_error():   # found live: take([]) on a typed table failed
    assert cc.matching(table([("http://a/", "a.org", "a.org")]), ["cpdl.org"]).num_rows == 0
