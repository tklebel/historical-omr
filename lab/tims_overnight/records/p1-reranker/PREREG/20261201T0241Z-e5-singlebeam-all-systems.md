# E5: single-beam reranker across all five systems (MuSViT 40k extension)

Written before any E5 compute. E1 (beam-only features, round C) gave no gain; E3-A (+ five-model forced log-probs) gave
-0.0087 on round C (n=3). The brief asks to apply the reranker to the MuSViT 40k n-best.

## Hypotheses (falsifiable)
H1: With beam-only features (E1 set), a reranker trained on all five systems' beams (round C s0-s2, MuSViT 40k s0-s1; training
fold songs only) beats each MuSViT start's #53 samebars (0.1968 / 0.1561 tuning) by > 0.005 on average over the 2 MuSViT starts.
H2: Same with the E3-A feature set (beam-only + five-model forced log-probs) — expected to hold.

## Procedure
E1 procedure exactly (6-config grid, nested inner song CV, outer 5-fold song CV, salts p1 primary, p1b/p1c reported); training rows
= training-fold lines of all five systems' beam-8 (the systems are pooled; only the song split matters). SMB: trained on all tuning.
Each system evaluated on its own beam against its own samebars (paired song bootstrap 2,000). Round C results reported too
(they differ from E1/E3-A only by the larger training pool).

## Gain rule
As E1 for the MuSViT pair (n=2): mean gain > 0.005, both negative, both CIs exclude zero, tuplet-free mean change <= 0.

## Cost
CPU only, a few minutes. No new decoding (forced log-probs from E3 cover every candidate of every system's beam).
