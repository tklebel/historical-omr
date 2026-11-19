"""Controlled 1 MiB vs 4 MiB block test on the CC index (T153, Manager 2026-11-19): same host, same crawl, the same parts.

usage: .venv/bin/python ops/cc_block_test.py CRAWL NPARTS dry|real [--first N]
dry : per part and block size read only the parquet footer (a few requests), then COMPUTE the requests a full read_part would need
      (distinct blocks covering the footer and the column chunks of the matching row groups). Logged: data/bench/cc_block_dry.jsonl.
real: full read_part per part in the order 1,4,4,1,1,4,4,1... (each size twice per part), every request logged with time to first
      byte (requests' r.elapsed: send to headers) and total seconds (includes the limiter wait) in data/bench/cc_block_real.jsonl.
Every request goes through ingest/polite.py (rate cap host_caps.tsv, 0.1 req/s) so requests share the Common Crawl budget.
"""
import argparse, gzip, json, sys, time
from pathlib import Path
import pyarrow as pa, pyarrow.parquet as pq
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R)); sys.path.insert(0, str(R / "ops"))
import cc_walled_hosts as W
from ingest.polite import Polite


def blocks_needed(ranges, block):
    """Distinct block indexes covering the byte ranges [(start, length)]."""
    return {i for s, n in ranges if n > 0 for i in range(s // block, (s + n - 1) // block + 1)}


def needed_ranges(meta, size, keep):
    flen = meta.serialized_size
    out = [(size - flen - 8, flen + 8)]
    names = {W.COLS[i] for i in range(len(W.COLS))}
    for g in keep:
        rg = meta.row_group(g)
        for j in range(rg.num_columns):
            c = rg.column(j)
            if c.path_in_schema in names:
                start = c.dictionary_page_offset if c.has_dictionary_page and c.dictionary_page_offset else c.data_page_offset
                out.append((start, c.total_compressed_size))
    return out


def timed(client, log, part, block, tag):
    orig = client.get
    def get(url, **kw):
        t0 = time.time(); r = orig(url, **kw)
        log.write(json.dumps({"t": time.strftime("%FT%TZ", time.gmtime()), "part": part, "block": block, "tag": tag, "range": kw.get("headers", {}).get("Range"),
                              "bytes": len(r.content), "status": r.status_code, "ttfb_s": round(r.elapsed.total_seconds(), 3), "total_s": round(time.time() - t0, 2)}) + "\n"); log.flush()
        return r
    client.get = get


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("crawl"); ap.add_argument("nparts", type=int); ap.add_argument("mode", choices=["dry", "real"]); ap.add_argument("--first", type=int, default=0)
    a = ap.parse_args()
    client = Polite(min_interval_s=1.0)
    paths = gzip.decompress(client.get(f"{W.BASE}crawl-data/{a.crawl}/cc-index-table.paths.gz").content).decode().split()
    parts = [p for p in paths if "subset=warc/" in p and p.endswith(".parquet")][a.first:a.first + a.nparts]
    out = R / "data/bench"; out.mkdir(exist_ok=True)
    log = open(out / f"cc_block_{a.mode}.jsonl", "a")
    for k, p in enumerate(parts):
        name = p.rsplit("/", 1)[1][:10]
        order = [1 << 20, 4 << 20, 4 << 20, 1 << 20] if k % 2 == 0 else [4 << 20, 1 << 20, 1 << 20, 4 << 20]
        for rep, block in enumerate(order if a.mode == "real" else order[:2]):
            W.BLOCK = block
            reqs = []; timed(client, log, name, block, f"{a.mode}{rep}")
            f = W.RangeFile(client, W.BASE + p)
            if a.mode == "dry":
                meta = pq.ParquetFile(pa.PythonFile(f, mode="r")).metadata
                keep = W.groups_for(meta, set(W.WANTED[h] for h in W.WANTED))
                n = len(blocks_needed(needed_ranges(meta, f.size, keep), block))
                log.write(json.dumps({"part": name, "block": block, "mode": "dry_summary", "groups_kept": len(keep), "requests_computed": n + 1}) + "\n"); log.flush()   # +1: the size probe
            else:
                t0 = time.time(); W.read_part(client, p, list(W.WANTED))
                log.write(json.dumps({"part": name, "block": block, "mode": "real_summary", "rep": rep, "wall_s": round(time.time() - t0, 1)}) + "\n"); log.flush()
            client.get = type(client).get.__get__(client)


if __name__ == "__main__":
    main()
