# Common Crawl captures of the 7 walled hosts (CDX API counts, 2026-11-15T16:47:25Z)

Method: one CDX query per (host, crawl) at index.commoncrawl.org, newest crawl first, fields status and mime only, no page fetched, at most 0.5 req/s (ops/cc_cdx_counts.py). A host stops once its running total passes 10,000 captures, so every number below is a floor, not a total. Source files: data/enumerations/cc_cdx/{requests.jsonl (every request), counts.jsonl (one row per host and crawl), summary.json}.
Datasheet note: the CDX API robots.txt Disallows crawlers; it was used as documented, to count captures only (Ruggero 2026-11-14, "For index of cc, option a"). No page content was fetched from any of the 7 hosts.

| host | crawls queried | captures counted (stopped at >10,000) | status 200 | html | pdf | other mime |
|---|---|---|---|---|---|---|
| cpdl.org | 14 | 10,001 | 8,891 | 8,947 | 27 | 1,027 |
| gallica.bnf.fr | 11 | 10,001 | 8,850 | 9,982 | 12 | 7 |
| hymnary.org | 5 | 10,001 | 6,736 | 9,187 | 93 | 721 |
| cudl.lib.cam.ac.uk | 11 | 10,001 | 6,544 | 7,086 | 0 | 2,915 |
| nli.org.il | 15 | 10,001 | 632 | 9,357 | 0 | 644 |
| bndigital.bn.gov.br | 33 | 10,001 | 9,436 | 9,768 | 1 | 232 |
| musopen.org | 13 | 10,001 | 9,492 | 10,001 | 0 | 0 |

Reading: all 7 hosts have more than 10,000 captures in the newest 5 to 33 crawls (captures, not distinct URLs; the same URL in several crawls counts several times). The count cannot say how many distinct pages exist. The 10,000 stop was the written rule; a full count needs the columnar index sample (omr-crawl-cc-sample3, running).
Run notes: index API answered 504/502 often on the large queries; the unit crashed 15 times on a truncated JSON body (json.decoder.JSONDecodeError) and was restarted by systemd, resuming from counts.jsonl; no 403, 429 or 503 from index.commoncrawl.org. The CDX-vs-Parquet comparison waits for sample3 on the same crawls.
