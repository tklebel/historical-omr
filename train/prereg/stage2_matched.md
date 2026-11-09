# Stage 2: SMT LMX at equal compute to the 7B runs

Written 2026-11-09T09:09:21Z, before these runs exist. Issue #35. Parent #34.
## Runs (3)
SMT from scratch, recipe olimpic-synthetic-lmx:1, target LMX, 8,000 lines, 256,000 steps (6.4x the 40,000-step rows), seeds 0, 1, 2, same code and vocabulary as the 40,000-step LMX rows (226/184-token vocab as in the sizes grid). Linz or Vienna H100 idle queue (pick-lane), chained 4 h jobs resuming from last.pt. Run names smt.matched.lmx.s0-s2.
## Reading
OMR-NED on OLiMPiC scanned tuning-dev, lower is better; mean and sd over 3 seeds beside 7B LMX 0.2772 (sd 0.0733, n=3) and SMT LMX 40,000 steps 0.3376 (sd 0.0123, n=5). Compute per run about 6.4 H100-h (measured against 7B 6.4 and SMT 1.0), total about 19 H100-h of the 320 cap. Kill: seed 0 worse than 0.3576 (0.3376 + 0.02) stops the other seeds, reported at n=1.
