# T150 walled hosts, Common Crawl status-200 counts (draft 2026-11-21T04:47Z; no VERDICT yet)

Two index counts, both index only (no page fetched). A: CDX API, newest crawls first, stopped at 10,001 captures per host (ops/cc_cdx_counts.py, data/enumerations/cc_cdx/summary.json), so a floor, not a total. B: columnar index sample over the crawls done so far (ops/cc_walled_hosts.py, data/enumerations/walled_cc_hosts.json, 11-21 03:04Z; sample3 still running, 2020 crawl started).

| host | A: captures seen | A: status 200 | A: crawls | B: captures | B: status 200 | B: pdf |
|---|---|---|---|---|---|---|
| cpdl.org | 10001 | 8891 | 14 | 146082 | 146082 | 3186 |
| gallica.bnf.fr | 10001 | 8850 | 11 | 92434 | 92434 | 44 |
| hymnary.org | 10001 | 6736 | 5 | 127544 | 127544 | 421 |
| cudl.lib.cam.ac.uk | 10001 | 6544 | 11 | 106004 | 106004 | 0 |
| nli.org.il | 10001 | 632 | 15 | 118048 | 118048 | 58 |
| bndigital.bn.gov.br | 10001 | 9436 | 33 | 4582 | 4582 | 4 |
| musopen.org | 10001 | 9492 | 13 | 41772 | 41772 | 362 |

Open before the VERDICT lines: (1) each site's terms read and quoted (ops/probe.py, tripped hosts not reset; robots.txt of the four 403 hosts unreachable); (2) B reads only subset=warc, which Common Crawl documents as the responses that were stored; every row is status 200 by construction, so B's status-200 column equals its captures (this is the likely reason; I did not check each row's fetch_status field against the stored page). A counts every capture status (CDX), so A and B are not the same quantity. Basis: Ruggero 11-10 (origin Disallow does not bind documents already in CC; Italian law and licence decide).
