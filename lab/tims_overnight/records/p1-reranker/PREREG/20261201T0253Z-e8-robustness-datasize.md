# E8: robustness and data size of the pool reranker (E4a features)

Written before any E8 compute. E4a (nested LightGBM, pool + forced + full-pool MBR) gave tuning 0.1131 / 0.1137 / 0.1132
(salts p1/p1b/p1c) and SMB 0.0904 (trained on all tuning).

## Questions and hypotheses
E8a reverse transfer: trained on all 909 SMB systems (nested config choice by inner 5-fold song CV on SMB), tested on all 1,396
tuning lines. H: it beats medoid5 on tuning (0.1416) by more than 0.005 with CI excluding zero (a fold-free estimate on tuning).
E8b learning curve: outer 5-fold CV on tuning (salts p1, p1b, p1c), fixed config pair_large, training on a random 25 / 50 / 75 /
100 % of the training-fold songs (subset seed 0). H: NED at 100 % is lower than at 50 % by more than 0.003 (salt mean) — i.e. more
labelled lines would still help.
E8c more data from SMB: tuning outer CV (3 salts), training rows = training-fold tuning lines + all SMB lines, nested config choice
as E4a (inner folds over tuning songs; SMB rows always in training). H: salt-mean NED lower than E4a by more than 0.005.
(E8c uses SMB labels, so its SMB result is not reported.)

## Statistics
Paired song bootstrap 2,000 on tuning; salt means; same-sign rule as E4.

## Cost
CPU, about 15 min (sourced scripts/env.sh).
