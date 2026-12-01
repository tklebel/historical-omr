# E6: small neural listwise ranker over the five-system pool (brief: "then try a small neural ranker")

Written before any E6 compute. Comparison target: E4a (nested LightGBM, pool + forced + full-pool MBR features), tuning salts
p1/p1b/p1c 0.1131 / 0.1137 / 0.1132, SMB 0.0904.

## Hypothesis (falsifiable)
An MLP scorer (features -> 256 -> 128 -> 1, ReLU, dropout 0.1) trained listwise on the same features and folds beats E4a by more
than 0.005 pooled OMR-NED on the mean over the three fold salts.

## Procedure
Inputs: the E4a feature set (scripts/rlib.feat_cols of results/features/pool.e4.*.pkl, minus 'rank'); per training fold:
standardise with training-fold mean/std, NaN -> 0 plus a missing-indicator per column that has NaNs.
Losses (both tried, chosen by inner validation): (a) expected regret: sum over lines of sum_i softmax(s)_i * (ed_i - min ed) / 10;
(b) ListNet: cross-entropy to softmax(-(ed_i - min ed) / 2).
Inner validation: one song split of the outer training songs (sha256 salt + "nn" mod 5 == 0 is validation); Adam lr 1e-3,
weight decay 1e-5, batches of 32 lines, up to 40 epochs; choose (loss, epoch) by validation pooled NED of argmax picks; refit
on the whole outer training fold for that many epochs; 3 seeds, scores averaged. SMB: (loss, epoch) chosen by the same inner
split on all tuning; trained on all tuning.
Metric/statistics as E4 (paired song bootstrap vs E4a per salt; decision on the salt mean; same-sign and CI rules as E4).

## Cost
CPU (torch, 2 threads per job, 16 jobs), est. < 30 min.

## Kill criteria
If E6 is worse than E4a on the salt mean, keep the GBM; no further neural tuning.
