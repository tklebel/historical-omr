# P7 E5: voice-block reset before the #53 bar-sum rerank

Written 2026-12-01 ~03:32Z (ledger UTC authoritative), before any E5 output exists.

## Hypothesis
Computing #53 bar validity on beam hypotheses whose voice blocks are first reset to the bar start (E2's reset), and selecting
with the frozen samebars rule on that validity, then applying frozen E2 to the chosen hypothesis, lowers OMR-NED vs frozen
E2 applied to the original samebars pick, by more than 0.005 (mean of starts, all starts negative, CI excluding zero).
Secondary: report vs the original rerank (no P7) and the selection-only effect (reset picks without the duration solver).

## Design (no free parameters)
- Per hypothesis: xbar parse (blocks reset to the bar start); per bar, staff length = latest end over the staff's voices
  (quarter notes); time signature in force from the hypothesis; validity and samebars selection exactly as
  shared/scripts/sel_common.py (expected length = most common uniform bar length over all hypotheses of the line, except
  first bars; first bar may be a shorter pickup). Hypotheses that fail to parse get validity 0 (as #53's "ok" false).
- Then E2 frozen (params/E2_frozen.json) on the selected hypotheses (beam alternatives exclude the selected k).
- Systems: round C s0/s1/s2 (tuning all 1,396 and SMB dev2 909); MuSViT s0/s1 (tuning, SMB).
- Matched baseline: E2 on the original samebars picks (runs/rcALL_*_E2, runs/SMB_rc_*_E2, runs/MV_*_E2).

## Decision rule
Per system and set: mean gain vs matched baseline > 0.005, all starts negative, CI of the mean excludes zero; no-tuplet lines
not worse. Otherwise report the measured difference (Under-powered/negative).

## Cost
CPU only: parse 8 hypotheses per line; score only selected outputs.
