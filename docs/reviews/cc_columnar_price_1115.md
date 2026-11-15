# Price of the CC columnar index (Parquet) route, 2026-11-15T02:50Z

Route: data.commoncrawl.org cc-index/table/cc-main/warc/crawl=<C>/subset=warc/part-*.parquet, 300 parts per crawl,
read with 4 MB range requests, row groups pruned by url_host_registered_domain (ops/cc_walled_hosts.py). All 7 walled hosts in one pass.
This is the route option B already runs; the numbers below are measured from data/polite/probe_log.jsonl (task cc-walled).

| crawl | parts | range requests | bytes | requests per part | MB per part |
|---|---|---|---|---|---|
| CC-MAIN-2026-34 (all 300 parts) | 300 | 5,172 | 21.1 GB | 17 | 70 |
| CC-MAIN-2025-47 (88 of 300 parts so far) | 88 | 1,342 | 5.5 GB | 15 | 63 |

One crawl: about 4,600-5,200 requests, 19-21 GB. At 0.25 req/s: 5.1-5.8 h (503 holds at 0.125 make it longer).
One crawl per year, 6 crawls (2025..2020): about 31,000 requests, 120 GB, about 34 h.
Every crawl (about 100 since 2013): about 500,000 requests, 2 TB, about 23 days. Not worth it.
CDX API: counts all crawls in about 7 hosts x 100 crawls = 700+ small requests (1 per 2 s = 25 min) once it answers; it has answered 504 since 23:28Z (n=1 query shape, 5 lines).
Read: wait for CDX for the all-crawl counts (cheap if it ever answers); the columnar route gives the per-year sample (6 crawls, 34 h) and the check of the CDX counts on sampled crawls.
Estimate: per-part cost measured on 2 crawls (n=2); the 2025-47 figure is partial.
