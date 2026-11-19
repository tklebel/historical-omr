# T153: 1 MiB vs 4 MiB range requests on data.commoncrawl.org (controlled, 2026-11-19)

Same host (artemis), same crawl (CC-MAIN-2022-40), same part names, same code (ops/cc_block_test.py, full read_part), each part read 4 times in alternating order
(1,4,4,1 for part 6 and 8; 4,1,1,4 for part 7 and 9). Raw rows: data/bench/cc_block_real.jsonl (1,064 rows, 16 summaries). Run ended 15:22:46Z.
Limiter: 0.1 req/s on data.commoncrawl.org, shared with unit omr-crawl-cc-sample3 (so ~10-40 s per request).

DEVIATION: the Manager asked for 10 parts. I ran parts 6-9 (4 parts). Parts 7 and 8 hold no row group with a wanted domain, so they cost 3 requests in either size and say nothing about block size.
Only parts 6 and 9 are informative (2 parts, 4 reads of each). The dry count (footer only, parts 0-9, data/bench/cc_block_dry.jsonl) covers all 10 parts: ratio 3.25, sd 0.06, n=6 parts with row groups.

| part | block | requests | bytes (MB) | wall s per read (reads in order) | ttfb median s |
|---|---|---|---|---|---|
| 6 | 1 MiB | 216 | 223.6 | 8811, 3935 | 0.021, 0.007 |
| 6 | 4 MiB | 67 | 269.8 | 970, 1235 | 0.021, 0.006 |
| 9 | 1 MiB | 176 | 182.4 | 3306, 3048 | 0.007, 0.008 |
| 9 | 4 MiB | 53 | 213.9 | 968, 869 | 0.021, 0.022 |

Requests ratio 1 MiB / 4 MiB: part 6 3.22, part 9 3.32 (identical in every repetition; mean 3.27, n=2 parts). Bytes: 4 MiB reads 21% (part 6) and 17% (part 9) more bytes.
Wall ratio 1 MiB / 4 MiB per pair of reads: part 6 9.1 (first pair) and 3.2 (second pair); part 9 3.4 and 3.5. Part 6 first read ran 41 s per request, the others 10-25 s: the sharing with sample3 changed during the run, so the wall ratio of part 6 has a wide spread (3.2 to 9.1) and is not a block-size effect alone.

Network vs limiter: time to first byte median 0.005-0.022 s against 10-40 s total per request (n=1,064 rows). The wait is our limiter, not the network. With a rate cap in requests per second, fewer and larger requests finish the same bytes sooner: 4 MiB needs about 3.3x fewer requests for 17-21% more bytes.
Caveat: n=2 informative parts; one host/IP; limiter shared with another unit.
