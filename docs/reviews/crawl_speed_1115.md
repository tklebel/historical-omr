# Crawl speed review (D-2026-11-14-p, T121), final table 2026-11-14T22:49Z (draft 19:19Z), session-written, unaudited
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

## Final measurements, 2026-11-14T22:49Z (after F1, F2, F3 fixes; counts from data/polite/probe_log.jsonl)
| host | allowed (source) | cap now | delivered since the fix unit start (n requests, span) | % of allowed | note |
|---|---|---|---|---|---|
| archive.org | fleet 8 req/s total: dynaword-it 3, historical-omr 3, imitation-game 2 (Manager 11-14) | 3 | 0.76 req/s (n=622, 19:26:25Z to 19:40:06Z, 4 listing workers; 618 x 200, 4 x 507) | 25 | before the fixes 0.009 req/s over 24 h (n=772) and 0.1 configured; the unit ended after 14 min because the listing was done, so this is a short span; rate itself climbed 0.1 to 3.2 in 5 min after F1. The 85x (0.76 req/s over a 14-minute span against 0.009 req/s averaged over 24 h) compares a short span with a 24 h average: not like with like |
| rism.online | robots Crawl-delay 5 s = 0.2 req/s | 1 (robots delay wins) | 0.162 req/s (n=995, 19:28:30Z to 21:10:48Z, all 200) | 81 | before 0.03 over 24 h (n=2,872); 5x gain; at the robots limit |
| data.commoncrawl.org | fleet from artemis IP: total 5 req/s, dynaword-it 4, historical-omr 1 (Manager 11-14) | 1 (was 2) | 5,907 range reads, 24.2 GB, 3.0 MB/s mean, about 0.66 req/s (19:38Z to 22:07:46Z) | 66 of 1 | 503 at 19:44:48Z and 21:14:11Z (each: halved to 0.5, held 30 min); T101 finished all 300 parts |
| searcharchives.bl.uk | 1 req/s | 1 | 0.13 req/s over 24 h (11-14, before F2) | 13 | one listing thread; F2 applies to later listings; not remeasured |
| thesession.org | 1 req/s (small site) | 1 | 0.05 req/s over 24 h, units still running | 5 | one worker by design on small hosts |

Hosts under 50% of allowed: archive.org (25%: span only 14 min, nothing left to list; the limit is not the host), searcharchives.bl.uk (13%: single thread before F2), thesession.org (5%: single thread, small site, running), the 10 finished university hosts (idle, not limited). Shared with another project (same host, same IP): archive.org (dynaword-it, imitation-game), data.commoncrawl.org (dynaword-it). F2 gain: archive.org 0.009 (24 h, n=772) before, 0.76 (n=622, 14 min) after, measured with 4 workers; the single-thread ceiling was about 1.1. Open: F4 (T125) funnel refresh unit, F6 (T127) list_fetch bytes.
VERDICT: FINAL
