# PREREG amendment 2026-12-01T06:20Z — to 20261201T0600Z-ts120k-guard (written before any ts40k-seeds23 or 120k output exists)

## What happened
The guard G's own kill check (≤ 2% of non-runaway lines changed in every arm) failed on ts40k seeds 0/1: lmx-s0 tuning 35 of 1,383
non-runaway lines (2.5%), almost all through G's bar-count cap (results/guard/check_s0-1.json, scripts/guard_check.py). As the
prereg says: G is reported, but it is not a deploy path. G numbers stay descriptive.

## G1 (replaces G as the candidate guard; designed after seeing seeds 0/1, so seeds 0/1 G1 numbers are "chosen on tuning")
- G1 = G's per-bar part only: keep bars in order; stop at the first bar with more tokens than the format's training p99.99
  tokens-per-bar (LMX 408, TS 525; constants unchanged, results/guard/constants.json); that bar is dropped. No bar-count cap.
  On seeds 0/1 it changes at most 0.23% of non-runaway lines and catches every LMX runaway and 64-88% of TS runaways (multi-bar
  TS runaways are not caught).
- Same kill check: G1 is a deploy path only if it changes ≤ 2% of non-runaway lines in every arm and set of the experiment it is
  used in (checked on ts40k-seeds23 and on the 120k outputs before reading their scores).
- Runs: G1<arm>, G1<arm>R.

## ts120k primary (replaces "GTS vs GLMXR")
- If G1 passes its check on the 120k outputs: D = NED(TS + G1) - NED(LMX + G1 + P7 reset).
- Otherwise: D = NED(TS raw greedy) - NED(LMX + P7 reset).
- Same rule as before: mean D < -0.005, all starts negative, song-bootstrap CI excludes 0, non-tuplet lines not worse. n = starts
  that finish (4, or 2 if MUSICA fails; stated). Everything else in the ts120k prereg is unchanged.

## ts40k-seeds23
Also report G1 arms (clean test of G1's check on unseen outputs) next to the preregistered 4-start ts vs lmx analysis.
