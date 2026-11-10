# Part G verdict, SMT-256k (#35) vs 7B LoRA, tuning-dev (2026-11-10, unaudited)

Code: eval/partg_verdict.py (tests/test_partg_rule.py, 6 tests, red then green). Harness 47ede4e5f495926e, OLiMPiC scanned tuning-dev 1,396 lines, 100 songs, 3 seeds each (7B at logged batch 4), OMR-NED, lower is better. Pooled per line over seeds, song-level paired bootstrap.

| comparison | mean NED | gap | paired CI 95% of (first minus second) | symbol ratio (predicted/GT, first) | hit_max_len (sum, first/second) | verdict |
|---|---|---|---|---|---|---|
| SMT-256k vs 7B | 0.2548 vs 0.2436 | 7B better by 0.011 | [-0.0215, +0.0416] | 0.934 | 10 / 1 | no win: gap < 0.02, CI spans 0, ratio outside [0.97, 1.03], hit_max_len above incumbent + 5 |
| 7B vs SMT-256k | 0.2436 vs 0.2548 | 7B better by 0.011 | [-0.0415, +0.0216] | 0.918 | 1 / 10 | no win: gap < 0.02, CI spans 0, ratio outside [0.97, 1.03] |

Reading: nothing resolved between the two. Both models write 7-8% fewer symbols than the ground truth. Zeus has one seed, so no 3-vs-3 verdict against it (rule needs 3 seeds each).
Note: harness numsyms is symbols in both scores, so predicted symbols = numsyms - gt_numsyms (first version of the code divided by numsyms directly and gave ratio 1.93, fixed before this table).
