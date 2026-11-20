# Big-infrastructure walled hosts: breaker cycle (T151, D-2026-11-19-a)

Draft at 2026-11-19T12:3xZ (no VERDICT line yet: the 3rd restart label and the daily 1 req/s tries are still to come). Source: data/polite/<host>.rate.log, .blocks.jsonl, <host>.json.

| Host | Restarts so far (rate.log, all with a robots.txt probe by ops/wall_probe.sh) | Each restart | Last answer | State |
|---|---|---|---|---|
| cudl.lib.cam.ac.uk | 02:50Z (label cycle 1), 04:48Z (1), 06:47Z (2) | 5 x 403 on robots.txt, tripped again | 403 CloudFront, 06:48:02Z | tripped, state cycle 3 |
| gallica.bnf.fr | 02:50Z (1), 04:48Z (1), 06:48Z (2) | 5 x 403, tripped | 403 cloudflare, 06:48:33Z | tripped, state cycle 3 |
| bndigital.bn.gov.br | 04:47Z (1), 06:48Z (1), 08:47Z (2) | 5 x 403, tripped | 403 cloudflare, 08:48:09Z | tripped, state cycle 3 |
| nli.org.il | 04:49Z (1), 06:49Z (1), 08:48Z (2) | 5 x 403, tripped | 403 cloudflare, 08:48:40Z | tripped, state cycle 3 |

Notes: the log label repeats "cycle 1" at the second restart (my wall_probe.sh run re-tripped the host before the label advanced); three restarts per host are done. The saved answers are headers plus the first 300 characters of the body (15 rows per host in blocks.jsonl): no body names our crawler or says automated access is forbidden (reason "Forbidden", server CloudFront or cloudflare). Limit: only 300 characters of body are kept, so a longer message further down would not be seen. No content was fetched from any of the four hosts. Small hosts (hymnary, musopen, cpdl and the 7 T152 hosts) stay stopped.

## Update 2026-11-20T12:50Z: restart 3 of 3 done, daily tries next
I ran ops/wall_probe.sh for each host (the restart only happens when a caller makes a request). Each host restarted at 2.0 req/s (rate.log label "cycle 3 of 3"), answered 403 three times (halved 1.0, 0.5, 0.25), then five 403 in total, tripped again; robots.txt probe result "tripped after 5 x 403". State cycle is now 4, so the next try is the daily one at min(cap, 1 req/s), due 24 h after the trip.
| Host | Restart 3 | Last answer (blocks.jsonl) | Next daily try due (not before) |
|---|---|---|---|
| cudl.lib.cam.ac.uk | 12:47:53Z-12:48:24Z | 403 CloudFront, no Retry-After, HTML body | 2026-11-21T12:48Z |
| gallica.bnf.fr | 12:48:24Z-12:48:56Z | 403 cloudflare, no Retry-After, HTML body | 2026-11-21T12:49Z |
| bndigital.bn.gov.br | 12:48:56Z-12:49:27Z | 403 cloudflare, HTML body | 2026-11-21T12:49Z |
| nli.org.il | 12:49:28Z-12:49:59Z | 403 cloudflare, HTML body | 2026-11-21T12:50Z |
Cycles 1-3 are all 403 on all four hosts. Still no VERDICT line: it is written after the daily 1 req/s try (the Manager's wording: "when the daily 1 req/s try ends"). Correction to the 11-19 table: the cycle 3 restart was not done on 11-19; the hosts had a 24 h wait only after cycle 3 here (restart 3 ran today because it only starts when a request is made, and I made none between 09:00Z and 12:47Z).
