# E4: full-pool pinned-scorer MBR features and bagging for the pool reranker

Written before any E4 compute. E3-B (pool + forced log-probs) scored 0.1198 / 0.1125 / 0.1242 on tuning for fold salts
p1 / p1b / p1c (medoid5 0.1416), SMB 0.0912. Fold-salt spread ~0.01 shows high variance of the nested config choice.

## Hypothesis (falsifiable)
Adding (a) MBR features from pinned-scorer distances between ALL candidates of the five-system pool and (b) a bagged ranker
(no inner config selection: the per-line z-scored scores of 4 configs {pair_small, pair_large, lrank_small, lrank_large} x 3 seeds
{0, 1, 2}, averaged) lowers pooled OMR-NED on tuning by more than 0.005 vs E3-B's nested reranker, averaged over the three fold
salts p1, p1b, p1c (same folds, same candidates, same labels).

## New features (truth-free)
For each candidate i: d_sym(i, j) = (ed(pred=i, truth=j) + ed(pred=j, truth=i)) / 2 over all other pool candidates j (pinned
scorer 646bef94; uncomputable = 10,000). Uniform MBR risk = mean_j d_sym; normalised risk = mean_j d_sym / ((np_i + np_j)/2);
membership-weighted risk (weight of j = number of systems whose beam holds j); posterior-weighted risk (weight of j =
softmax over the line of the five-model summed forced log-prob f_ens, temperature 1 and per-token-normalised temperature);
nearest-neighbour distance; rank of each risk in the line; difference to the line minimum.

## Arms (all with the E3-B feature set as the base)
- E3-B nested (re-run on the same frames for an exact pairing; must reproduce E3-B's picks).
- E4a: + MBR features, nested (same grid/procedure as E1-E3).
- E4b: E3-B features, bagged.
- E4c (primary): + MBR features, bagged.
Primary comparison: E4c vs E3-B nested, per salt paired song bootstrap; decision on the mean over salts: mean gain > 0.005,
all 3 salts same sign, CI excludes zero on at least 2 of 3 salts, tuplet-free mean change <= 0.
SMB dev2: each arm trained on all tuning (bagged arms need no choice; nested arms use the tuning-OOF choice). Reported, not used
for any choice. Also reported vs medoid5.

## Non-learned secondary
R2: max bar validity, then lowest full-pool uniform MBR risk (pinned). Reported only.

## Cost
About 3.1 M pinned-scorer comparisons on CPU (est. 5-15 min on 64-96 workers), LightGBM about 10 min.

## Kill criteria
If E4c does not beat E3-B by more than 0.002 on the salt mean, keep E3-B (or E2, cheaper) as the method and stop
tuning the pool reranker.
