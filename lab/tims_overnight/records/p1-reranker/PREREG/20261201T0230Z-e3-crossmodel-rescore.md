# E3: cross-model rescoring features for the reranker (single beam and five-system pool)

Written 2026-12-01 02:30Z, before any forced scoring was run. E1 (no gain from single-beam features) is the motivation:
the oracle gap needs evidence from outside one model's beam.

## Inputs (new compute)
For every tuning line (1,396) and SMB dev2 system (909): the union of the beam-8 candidates of five systems (round C s0, s1, s2;
MuSViT 40k s0, s1; up to 40 distinct LMX strings per line). Each candidate is teacher-forced through each of the five models
(the same incremental decoder step the beam search used, fp32, the image encoded once per line), giving per-token log-probs.
Check before use: a model's forced log-prob of its own beam candidates must reproduce the stored beam log-prob (median absolute
difference < 1e-3, 99th percentile < 1e-2); otherwise stop.

## Hypotheses (falsifiable)
A. Single beam (n = 3 round C starts): the E1 reranker procedure (identical grid, nested song CV, folds salt p1, training pooled
   over the three starts) with the E1 features plus cross-model features picks hypotheses with pooled OMR-NED lower than #53
   samebars by more than 0.005 (mean over starts).
B. Five-system pool (40 candidates per line): the same procedure over the pooled candidates (features: each candidate's own-beam
   E1 features, its system id, cross-model features, agreement with the other systems' candidates) beats the #156 five-system
   medoid (0.1416 tuning, to be reproduced with the pinned scorer before use) by more than 0.005 on tuning.

## Cross-model features
Per candidate and per model m in the five: summed log-prob, log-prob per token, difference to the best candidate of the line
under m, rank under m, minimum token log-prob, count of tokens with log-prob < log(0.5); plus their means over the models other
than the candidate's own system, and the summed log-prob over all five (ensemble). Unknown tokens (if vocabularies differ) are
counted and charged log-prob -20.

## Non-learned secondary rules (reported, no CV needed)
- ens5: argmax of the five-model summed log-prob; ens5-samebars: #53 samebars filter (same bar count as top-1, max validity),
  then ens5 as the tie-break instead of the own log-prob. For A within each start's beam, for B over the pool.

## Metric, baselines, margin, statistics
Pooled OMR-NED from the stored pinned-scorer edits of each candidate (every candidate is already scored). A: matched baseline #53
samebars per start (0.1743 / 0.1748 / 0.1919; SMB 0.1516 / 0.1575 / 0.1631), also reported vs the E1 reranker. B: matched
baseline medoid5 (reproduced), also #53 consensus over round C (0.1618) and the best single system. Paired song bootstrap 2,000.
Gain rule as E1: mean gain > 0.005, all starts same sign (A), CI excludes zero, tuplet-free lines mean change <= 0.
B has one pool (n = 1); fold salts p1, p1b, p1c are reported as a stability check, salt p1 is the primary.
SMB dev2: train on all tuning, test on SMB, never used for choices.
Note: A uses five decodes' worth of models at test time (as do consensus and medoid); it is compared to samebars as the brief asks,
and the cost is stated.

## Really tested
Every tuning pick comes from a model that never saw the line's song (asserted); SMB untouched by any choice.

## Cost
GPU: one free lab card (mokosh GPU 1), five processes (one per model), estimated under 1 h for 2,305 lines x <= 40 candidates.
CPU: medoid pair distances (pinned scorer, 20 directed pairs per line, about 46k comparisons) plus minutes of LightGBM.

## Kill criteria
- Forced-scoring check fails: stop and fix.
- Medoid5 reproduction differs from 0.1416 by more than 0.0005: B's baseline is reported as reproduced-value only, with a note.
- If A's ens5-samebars and the learned A both fail to beat samebars by more than 0.002 on average, cross-model likelihood is not
  informative for this beam: write it up and stop that line.
