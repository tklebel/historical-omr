# E10: how many systems does the pool reranker need?

Written before any E10 compute. E4a (five systems) gives tuning salt mean 0.1133 vs medoid5 0.1416.

## Subsets and matched baselines (same systems' n-best, same scorer; only the selection differs)
- S3rc = round C s0, s1, s2 (PRIMARY): baseline consensus53 = medoid over the three samebars picks (0.1618 tuning; 0.1305 SMB).
- S4 = round C s0-s2 + MuSViT s1: baseline medoid4 (the #156 rule over these four picks).
- S2 = round C s0 + MuSViT s1: baseline the better single system's samebars (MuSViT s1 0.1561) (= medoid of two with #156 ties).
- S2mv = MuSViT s0 + s1: baseline medoid of two (= MuSViT s1 samebars by the #156 tie order).

## Procedure
For each subset: candidates = union of the subset's beam-8 lists; all E4a features rebuilt restricted to the subset
(membership/ranks per subset system, bar table with E over the subset, pinned distances to the subset's samebars picks and full
MBR over the subset pool taken from the existing all-pairs distance matrices, forced log-probs from the subset's models only,
token statistics). E4a procedure (6-config grid, nested inner song CV, outer 5-fold song CV, salts p1/p1b/p1c), SMB trained on
all tuning. Check: the medoid baselines recomputed from the all-pairs matrices must reproduce medoid5 0.1416 and consensus53
0.1618 exactly.

## Hypothesis (falsifiable)
For S3rc, the pool reranker beats consensus53 by more than 0.005 on the tuning salt mean, all salts same sign, CI excludes zero
for salt p1, tuplet-free lines not worse, SMB same direction. Other subsets: same rule against their baselines (reported).

## Cost
CPU only (about 1,800 LightGBM fits, ~10-15 min at 64 workers with scripts/env.sh).
