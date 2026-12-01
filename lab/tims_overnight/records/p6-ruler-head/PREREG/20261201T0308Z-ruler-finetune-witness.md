# P6 E4: a ruler fine-tune of round C as an x witness for reranking round C n-best

Written 2026-12-01 03:08Z (real UTC), before any compute for this experiment. Motivation: E2 found that a probe on frozen round C states
places notes only to ~26 px (renders) and much worse on scans, too coarse to judge rhythm. Here the x witness is a COPY of each round C
checkpoint fine-tuned with the ruler loss (gradient into the trunk), so its states are shaped to carry x. The n-best and the base
model stay the original round C ones (the best pipeline input); only the witness changes.

## Hypothesis (falsifiable)
Using the ruler fine-tuned copy's x^ in the onset-vs-x penalty, the #53 samebars rerank (tie-break logp - w*C) of the original round C
beam-8 n-best lowers tuning OMR-NED by more than 0.005 versus #53 alone (mean over the 3 round C starts).

## Arms
- ruler-ft-sK: round C sK weights (beat2.agerender.s0, beat3.agerender.s1/s2; md5 04e5de65 / 5bd42a60 / 52b52371) fine-tuned 10,000
  steps with scripts/train_p6.py (P6_INIT, P6_ARM=ruler, lambda 0.05; fresh AdamW lr 1e-4; same data, batch, augmentation, padding as E1;
  seed K).
- ctrl-ft-sK (matched witness control): the same, P6_ARM=ctrl (head on detached states; trunk fine-tuned on CE only).
- Baseline: #53 samebars on the same stored n-best (w = 0): tuning 0.1803 mean (n=3).
- For each witness: x^ of every stored hypothesis (scripts/tf_xpred.py, head 'ckpt', its own fine-tuned model, decode-path pictures).
- w chosen on SMB dev2 per arm (grid {0, 0.25, 0.5, 1, 2, 4, 8, 16}, lowest mean SMB OMR-NED over 3 starts); tuning scored once.

## Metric and decision
Tuning OMR-NED of the picks (stored per-hypothesis scores from the pinned scorer), paired with #53 on the same n-best. Counts if mean
gain > 0.005, all 3 starts same sign, song-bootstrap CI (pooled) excludes zero, non-tuplet lines not worse. Also reported: the ctrl-ft
witness result (does accuracy matter), rhythm (wrong-length bar share; R1 cost on changed lines), x^ diagnostics on scans (share of
decreasing x^ between consecutive later-onset notes, chord-mate |dx|), held-out x error (scripts/heldout_x.py, 200 lines).
Side result (not a decision, reported): greedy OMR-NED of the fine-tuned models themselves (tuning, SMB) vs the stored round C greedy.

## Really tested
ruler-ft held-out x L1 < 16 px and its scan diagnostics clearly better than E2's probe (decreasing share < 25%). Otherwise Under-powered.

## Cost
MUSICA Linz, one full node (4x H100), 6 runs x 10k steps packed 2 per GPU (~1 h), then teacher forcing and greedy decodes (~30 min).
Scoring of greedy outputs on pippi CPU.

## Kill
w = 0 must reproduce #53 exactly. If the fine-tune diverges (CE > 0.2 on training batches after 2k steps), stop and report.
