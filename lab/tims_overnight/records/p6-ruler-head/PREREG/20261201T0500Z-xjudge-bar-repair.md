# P6 E7: x-consistency as a judge for P2's bar-local repair candidates

Written 2026-12-01 ~04:55Z (real UTC), before any E7 compute. Motivation: E4/E5 show the x signal is accurate on scans (ruler-ft
witnesses) but an 8-best list leaves little to choose. P2's bar-local constrained beam (W=64, K=16 valid bars per target bar)
offers many rhythm alternatives; P2's judge (sum of three round C models' full-line log-prob deltas) picks a rhythm-right bar in
365 cases where some candidate is rhythm-right in 562 (P2 FINAL). Onset-vs-x consistency is a rhythm-specific judge.

## Hypothesis (falsifiable)
Adding the x-consistency change of each candidate to P2's three-model judge (score = delta - w * dC) lowers tuning OMR-NED versus
P2's three-model + skip selection on the same candidates at the same T by more than 0.005 (mean over round C starts s0-s2).

## Method
- Inputs (read-only copies): P2 work/inputs/<set>.<start>.jsonl (the #53 picks), work/xscore_merged/<set>.<start>.jsonl (W=64 candidates
  with own + two other-model deltas), P2's skip rule (scripts/skiprule.py + deps), P2's scorer (scripts/score_lines.py, cache seeded
  from P2's score_cache files; my copy writes only to my folder).
- x^: each candidate spliced alone into the line, teacher-forced by the E5 re-fitted ruler-ft witness of the same start
  (ckpt_e4/p6-ruler-ft-sK + results/e5_refit/head_ruler-ft-sK.pt); dC = C(spliced) - C(original pick) with C = S1 + S2
  (scripts/lmx_onsets.penalty), x^ of the original from out/e5.
- Selection per target bar (skip rule on, as P2): argmax of delta - w*dC; accept if delta - w*dC >= -T with T = 60 (P2's T* for
  three-model + skip, chosen by P2 on SMB). Accepted bars spliced together; lines scored with the pinned scorer.
  w = 0 must reproduce P2's three_model_skip tuning number at T = 60 (0.1688 mean; per start in P2 results.json).
- w chosen on SMB dev2 (grid {0, 0.5, 1, 2, 4, 8, 16, 32, 64} log-prob units per picture height; lowest mean SMB OMR-NED over 3 starts);
  tuning scored once at that w.
- Decision: mean gain > 0.005 vs P2 three_model_skip (T=60), all 3 starts same sign, song-bootstrap CI (pooled) excludes zero,
  non-tuplet lines not worse. Also reported: rhythm-right chosen bars (P2's bar signatures vs truth), lines changed.

## Really tested
x^ exists for >= 99% of candidates; dC separates candidates in most target bars.

## Cost
MUSICA ~20 min GPU (46k candidate lines teacher-forced); pippi CPU scoring of the new spliced lines (cached), ~30 min.

## This does not test
x as a constraint inside the bar-local beam, W=128 candidates, the five-model judge.
