# Crawl speed review (D-2026-11-14-p, T121), draft 2026-11-14T19:19:02Z, session-written, unaudited
Delivered rate = requests in data/polite/probe_log.jsonl in the last 24 h (every fetch of ops/probe.py, so listing, acquire and sweep probes) divided by 86,400 s, and over the busy span. 433 hosts, 34,527 requests in 24 h. Configured = data/polite/<host>.json rate; default 1 req/s (ingest/polite.py). Not yet measured: bytes/s of acquire downloads (jobs/fetch_*.sh do not write to probe_log), Common Crawl (0 requests: T101 gated on Ruggero).

| host | allowed (source) | configured now | delivered 24 h (busy span) | limiter | fix | expected speed-up |
|---|---|---|---|---|---|---|
| searcharchives.bl.uk | 1 req/s (no robots delay; fleet small-site rule, 2 req/s max) | 1 | 11,284 req, 0.13 req/s (0.23 over 13.7 h) | one listing thread per catalogue plus page latency; below the allowed rate | F2: 3 concurrent listing workers per host (polite lock keeps the rate cap) | up to 4x to 1 req/s |
| thesession.org | 1 req/s (small site) | 1 | 4,525 req, 0.05 (0.06 over 21.7 h) | one thread, latency | F2 | up to 8x, capped by 1-2 req/s |
| rism.online | robots Crawl-delay 5 s = 0.2 req/s | 0.1 (halved by a 403 on 2026-10-22, never raised) | 2,872 req, 0.03 (0.05 over 16.1 h) | recovery bug: the rate never rises after a 403 on a non-big host; delay 5 s allows 0.2 | F1: recovery step; hold the rate at the robots delay | up to 2x (0.1 to 0.2) |
| archive.org | fleet rule: start 5 req/s, +1 per 5 min, cap 8 (code starts at 1) | 0.1 (halved by 429s 2026-10-27, never raised) | 772 req, 0.009 (0.011 over 20.3 h) | the same recovery bug plus latency window of 20 answers kept in memory per process: probe.py processes are short, so the ramp never starts again | F1 (persist latencies in the state file, recover after hold), F3 (big-host start 5 req/s) | 50x to 500x for archive.org (0.1 to 5-8 req/s) |
| yorkspace, kuleuven, kramerius, mcgill, anu, univie, yale, rochester, kb.dk, uva (10 hosts) | 1 req/s | 1 | 0.003 to 0.024 req/s, each busy 1 to 15 h | listing and probe processes are one thread each; hosts finished their lists in 1 to 15 h, so low average is idle time, not a limit | none needed (finished) | none |
| IMSLP (imslp.org) | robots Crawl-delay 2 s = 0.5 req/s | 1 default, 2 s wins | 0 in 24 h | not fetched: T58 resolution done, scans fetch not started; the mirror question is T108 (Ruggero) | T108 answer; acquire step after it | not measurable yet |
| Common Crawl copies of the 7 walled hosts | fleet budget 8 req/s total, others 2 | none | 0 | gated on Ruggero (T101) | wait | n/a |
| national-library IIIF hosts (BL, ONB, others) | per host as above | 1 | included above | disk and OCR are not limits yet: no scan download ran in 24 h | acquire step | n/a |

## Why the acquire funnel was stale 86.8 h
data/sweep/funnel.tsv was last written 2026-11-10T04:07Z, funnel_stage.tsv 2026-11-12T00:48Z. Nothing writes them on a timer: build_funnel.py and acquire.py apply run only when a tick calls them, and ticks from 11-10 to 11-14 went to the catalogue listing, the plan-coverage audit, T111 and the audits. No acquire.py apply was run since the shared fix was not committed (loop prompt item 1).  Fix F4: a standing row plus an omr-funnel-refresh unit run daily by the caretaker (command: build_funnel.py, check: funnel.tsv younger than 26 h).

## Fix rows (each with a date and a check; ledger ids to follow)
- F1 polite.py: persist the latency window in data/polite/<host>.json and recover a halved rate (double after the hold, back to the base rate in 4 steps); test red then green; check: pytest tests/test_polite_recovery.py; date 2026-11-16.
- F2 listing concurrency: 3 workers per host in ops/list_all.py for hosts with no robots delay above 1 s; check: delivered req/s per host in a new ops/host_rates.py over 24 h; date 2026-11-18.
- F3 big-host start: registry/big_hosts.txt gets national-library IIIF hosts after their limits are read (docs/published_limits_1113.md); start rate 5 req/s per the fleet rule; date 2026-11-17.
- F4 funnel refresh unit, date 2026-11-16.
- F5 ops/host_rates.py: the table above generated from probe_log.jsonl, daily, so the next review reads numbers not a hand count; date 2026-11-16.
VERDICT: DRAFT
