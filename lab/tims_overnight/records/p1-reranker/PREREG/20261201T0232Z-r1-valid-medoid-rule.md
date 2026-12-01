# R1: non-learned rule "bar validity, then pool medoid score" (chosen on tuning; SMB is its held-out test)

Written after E2's tuning results and its check script (results/e2/checks.json), where this rule scored 0.1237 on tuning
(medoid5 0.1416). It is therefore CHOSEN ON TUNING. Its SMB dev2 score has not been looked at.

## Rule (frozen here)
Per line, over the unique candidates of the five systems' beam-8 n-best (round C s0, s1, s2; MuSViT 40k s0, s1):
1. keep candidates with the highest #53 bar validity (expected bar length E = the #53 'expected' over all pool hypotheses);
2. among them pick the lowest medoid score = sum over the five systems' #53 samebars picks of the pinned-scorer edit distance
   averaged over both directions (distance to itself 0; uncomputable distance = 10,000);
3. remaining ties: lowest pool index (union order rc_s0, rc_s1, rc_s2, mv_s0, mv_s1, each in beam order).

## Hypothesis
On SMB dev2 (909 systems, never used for any choice), R1 scores lower pooled OMR-NED than medoid5 (0.1023) by more than 0.005,
with the paired song-bootstrap 95% CI excluding zero, and tuplet-free lines not worse (mean change <= 0).

## Also reported
The E2 learned reranker vs R1 on SMB (paired), R1 on tuning (chosen on tuning, for reference).

## Cost
Seconds (all distances already computed).
