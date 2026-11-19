# Big-infrastructure walled hosts: breaker cycle (T151, D-2026-11-19-a)

Draft at 2026-11-19T12:3xZ (no VERDICT line yet: the 3rd restart label and the daily 1 req/s tries are still to come). Source: data/polite/<host>.rate.log, .blocks.jsonl, <host>.json.

| Host | Restarts so far (rate.log, all with a robots.txt probe by ops/wall_probe.sh) | Each restart | Last answer | State |
|---|---|---|---|---|
| cudl.lib.cam.ac.uk | 02:50Z (label cycle 1), 04:48Z (1), 06:47Z (2) | 5 x 403 on robots.txt, tripped again | 403 CloudFront, 06:48:02Z | tripped, state cycle 3 |
| gallica.bnf.fr | 02:50Z (1), 04:48Z (1), 06:48Z (2) | 5 x 403, tripped | 403 cloudflare, 06:48:33Z | tripped, state cycle 3 |
| bndigital.bn.gov.br | 04:47Z (1), 06:48Z (1), 08:47Z (2) | 5 x 403, tripped | 403 cloudflare, 08:48:09Z | tripped, state cycle 3 |
| nli.org.il | 04:49Z (1), 06:49Z (1), 08:48Z (2) | 5 x 403, tripped | 403 cloudflare, 08:48:40Z | tripped, state cycle 3 |

Notes: the log label repeats "cycle 1" at the second restart (my wall_probe.sh run re-tripped the host before the label advanced); three restarts per host are done. The saved answers are headers plus the first 300 characters of the body (15 rows per host in blocks.jsonl): no body names our crawler or says automated access is forbidden (reason "Forbidden", server CloudFront or cloudflare). Limit: only 300 characters of body are kept, so a longer message further down would not be seen. No content was fetched from any of the four hosts. Small hosts (hymnary, musopen, cpdl and the 7 T152 hosts) stay stopped.
