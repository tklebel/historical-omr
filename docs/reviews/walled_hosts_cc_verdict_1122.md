# T150 walled hosts, Common Crawl status-200 counts (draft 2026-11-21T04:47Z; no VERDICT yet)

Two index counts, both index only (no page fetched). A: CDX API, newest crawls first, stopped at 10,001 captures per host (ops/cc_cdx_counts.py, data/enumerations/cc_cdx/summary.json), so a floor, not a total. B: columnar index sample over 7 crawls, 2020-50 to 2026-34, first 300 index parts each (ops/cc_walled_hosts.py, data/enumerations/walled_cc_hosts.json, 11-22 04:01Z; sample3 finished; 29 parts skipped on 503 SlowDown and not counted: 2021-43 1, 2022-40 1, 2023-50 14, 2024-38 13).

| host | A: captures seen | A: status 200 | A: crawls | B: captures | B: status 200 | B: pdf |
|---|---|---|---|---|---|---|
| cpdl.org | 10001 | 8891 | 14 | 186317 | 186317 | 3377 |
| gallica.bnf.fr | 10001 | 8850 | 11 | 114624 | 114624 | 107 |
| hymnary.org | 10001 | 6736 | 5 | 152067 | 152067 | 424 |
| cudl.lib.cam.ac.uk | 10001 | 6544 | 11 | 118210 | 118210 | 0 |
| nli.org.il | 10001 | 632 | 15 | 227502 | 227502 | 63 |
| bndigital.bn.gov.br | 10001 | 9436 | 33 | 5736 | 5736 | 4 |
| musopen.org | 10001 | 9492 | 13 | 44311 | 44311 | 362 |

Open before the VERDICT lines: (1) each site's terms read and quoted (ops/probe.py, tripped hosts not reset; robots.txt of the four 403 hosts unreachable); (2) B reads only subset=warc, which Common Crawl documents as the responses that were stored; every row is status 200 by construction, so B's status-200 column equals its captures (this is the likely reason; I did not check each row's fetch_status field against the stored page). A counts every capture status (CDX), so A and B are not the same quantity. Basis: Ruggero 11-10 (origin Disallow does not bind documents already in CC; Italian law and licence decide).
