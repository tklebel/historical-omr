"""T101: pages of the 7 walled hosts inside Common Crawl, read from the columnar index (cc-index table parquet on data.commoncrawl.org, the documented
bulk route; the CDX API is not used). Per part file: footer, then only the row groups whose url_host_registered_domain statistics can hold a wanted
domain, then only the columns needed. Every request goes through ingest/polite.py (2 req/s cap from registry/host_caps.tsv, 429/503 halve and hold).
usage: python ops/cc_walled_hosts.py CRAWL [--parts N]   e.g. CC-MAIN-2026-34
Output: data/enumerations/cc_walled/<CRAWL>.jsonl (one row per matching capture: url, mime, status, warc file, offset, length) and
data/enumerations/walled_cc_hosts.json {host: {pages, pdf, html, ...}} (atomic, rewritten from every crawl file there)."""
import argparse, collections, gzip, io, json, os, sys, tempfile, time
from pathlib import Path
import pyarrow as pa, pyarrow.parquet as pq

R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from ingest.polite import Polite, SlowDown   # noqa: E402

BASE = "https://data.commoncrawl.org/"
WANTED = {"cpdl.org": "cpdl.org", "gallica.bnf.fr": "bnf.fr", "hymnary.org": "hymnary.org", "cudl.lib.cam.ac.uk": "cam.ac.uk",
          "nli.org.il": "nli.org.il", "bndigital.bn.gov.br": "bn.gov.br", "musopen.org": "musopen.org"}   # host -> registered domain (the index column)
BLOCK = int(os.environ.get("OMR_CC_BLOCK", 4 << 20))   # bytes per range request; 4 MiB adopted by D-2026-11-19-b (T153: 3.3x fewer requests, ~20% more bytes)
COLS = ["url", "url_host_name", "url_host_registered_domain", "content_mime_type", "fetch_status", "warc_filename", "warc_record_offset", "warc_record_length"]


class RangeFile(io.RawIOBase):
    """Read-only file over HTTP range requests with a 4 MB block cache; every block is one polite request."""
    def __init__(self, client, url):
        self.c, self.url, self.pos, self.blocks = client, url, 0, {}
        r = client.get(url, headers={"Range": "bytes=0-0"})
        self.size = int(r.headers["Content-Range"].split("/")[1])
    def readable(self): return True
    def seekable(self): return True
    def tell(self): return self.pos
    def seek(self, off, whence=0):
        self.pos = off if whence == 0 else self.pos + off if whence == 1 else self.size + off
        return self.pos
    def _block(self, i):
        if i not in self.blocks:
            lo = i * BLOCK
            t0 = time.time()
            r = self.c.get(self.url, headers={"Range": f"bytes={lo}-{min(self.size, lo + BLOCK) - 1}"})
            assert r.status_code == 206, r.status_code
            self.blocks[i] = r.content
            secs = max(time.time() - t0, 1e-3)
            with open(R / "data/polite/probe_log.jsonl", "a") as f:   # the speed table (ops/host_rates.py) counts these as downloads of data.commoncrawl.org
                f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "kind": "download", "host": "data.commoncrawl.org", "url": self.url.rsplit("/", 1)[1][:30],
                                    "bytes": len(r.content), "seconds": round(secs, 2), "bytes_per_s": round(len(r.content) / secs), "task": "cc-walled"}) + "\n")
        return self.blocks[i]
    def read(self, n=-1):
        end = self.size if n < 0 else min(self.size, self.pos + n)
        out = b"".join(self._block(i) for i in range(self.pos // BLOCK, (end - 1) // BLOCK + 1))[self.pos % BLOCK: self.pos % BLOCK + end - self.pos] if end > self.pos else b""
        self.pos = end
        return out
    def readinto(self, b):
        d = self.read(len(b)); b[:len(d)] = d; return len(d)


def groups_for(meta, domains):
    """Row groups whose statistics on url_host_registered_domain allow one of `domains` (no statistics: keep it)."""
    ci = meta.schema.names.index("url_host_registered_domain")
    keep = []
    for g in range(meta.num_row_groups):
        st = meta.row_group(g).column(ci).statistics
        if st is None or not st.has_min_max or any(st.min <= d <= st.max for d in domains):
            keep.append(g)
    return keep


def matching(table, hosts):
    """Rows whose host is one of `hosts` or a subdomain of it."""
    names = table.column("url_host_name").to_pylist()
    idx = [i for i, h in enumerate(names) if h and any(h == w or h.endswith("." + w) for w in hosts)]
    return table.take(pa.array(idx, type=pa.int64()))


def match_groups(pf, keep, hosts):
    """Match one row group at a time: joining many row groups first overflowed a string column's 2 GB offsets on a big part (CC-MAIN-2021-43, 11-20 'offset overflow while concatenating')."""
    parts = [matching(pf.read_row_group(g, columns=COLS), hosts) for g in keep]
    return pa.concat_tables(parts)


def read_part(client, path, hosts):
    f = RangeFile(client, BASE + path)
    pf = pq.ParquetFile(pa.PythonFile(f, mode="r"))
    keep = groups_for(pf.metadata, set(WANTED[h] for h in hosts))
    if not keep:
        return None, 0
    return match_groups(pf, keep, hosts), len(keep)


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("crawl"); ap.add_argument("--parts", type=int, default=0); a = ap.parse_args()
    client = Polite(min_interval_s=1.0)
    out = R / "data/enumerations/cc_walled"; out.mkdir(parents=True, exist_ok=True)
    paths = gzip.decompress(client.get(f"{BASE}crawl-data/{a.crawl}/cc-index-table.paths.gz").content).decode().split()
    parts = [p for p in paths if "subset=warc/" in p and p.endswith(".parquet")][: a.parts or None]
    done = out / f"{a.crawl}.done"
    seen = set(done.read_text().split()) if done.exists() else set()
    f = open(out / f"{a.crawl}.jsonl", "a")
    for p in parts:
        if p in seen:
            continue
        try:
            t, ng = read_part(client, p, list(WANTED))
        except SlowDown as e:   # S3 backpressure on this object after four tries: leave it undone (a restart retries it) and go on
            print(p.rsplit("/", 1)[1][:10], "skipped, 503 SlowDown", flush=True); open(out / f"{a.crawl}.skipped", "a").write(f"{time.strftime('%FT%TZ', time.gmtime())} {p}\n")
            continue
        for r in (t.to_pylist() if t is not None else []):
            f.write(json.dumps({k: r[k] for k in COLS if k not in ("url_host_registered_domain",)}) + "\n")
        f.flush(); open(done, "a").write(p + "\n")
        print(p.rsplit("/", 1)[1][:10], "groups", ng, "rows", 0 if t is None else t.num_rows, flush=True)
    summary = {h: collections.Counter() for h in WANTED}
    by_crawl = {}
    for jf in sorted(out.glob("*.jsonl")):
        by_crawl[jf.stem] = {h: collections.Counter() for h in WANTED}
        for l in open(jf):
            r = json.loads(l)
            h = next(w for w in WANTED if r["url_host_name"] == w or r["url_host_name"].endswith("." + w))
            mt = (r["content_mime_type"] or "")
            for c in (summary[h], by_crawl[jf.stem][h]):
                c["pages"] += 1
                c["status_200"] += r["fetch_status"] == 200
                c["pdf" if "pdf" in mt else "html" if "html" in mt else "other"] += 1
    tmp = tempfile.mkstemp(dir=R / "data/enumerations")[1]
    Path(tmp).write_text(json.dumps({h: dict(c) for h, c in summary.items()}, indent=1)); os.replace(tmp, R / "data/enumerations/walled_cc_hosts.json")
    tmp = tempfile.mkstemp(dir=R / "data/enumerations")[1]
    Path(tmp).write_text(json.dumps({c: {h: dict(v) for h, v in d.items()} for c, d in by_crawl.items()}, indent=1)); os.replace(tmp, R / "data/enumerations/walled_cc_by_crawl.json")


if __name__ == "__main__":
    main()
