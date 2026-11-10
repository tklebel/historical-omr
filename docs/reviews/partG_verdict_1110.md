# Part G verdict, SMT-256k (#35) vs 7B LoRA, tuning-dev (2026-11-10, unaudited)

Code: eval/partg_verdict.py (tests/test_partg_rule.py, 36 test functions, 70 cases, red then green; 11 mutants of the first version that survived are now killed, run in docs/reviews/partG_mutate_1110.txt). Harness 47ede4e5f495926e, OLiMPiC scanned tuning-dev 1,396 lines, 100 songs, 3 seeds each (7B at logged batch 4), OMR-NED, lower is better. Pooled per line over seeds, song-level paired bootstrap.

| comparison | mean NED | gap | paired CI 95% of (first minus second) | symbol ratio (predicted/GT, first) | hit_max_len (sum, first/second) | verdict |
|---|---|---|---|---|---|---|
| SMT-256k vs 7B | 0.2548 vs 0.2436 | 7B better by 0.011 | [-0.0215, +0.0416] | 0.934 | 10 / 1 | no win: gap < 0.02, CI spans 0, ratio outside [0.97, 1.03], hit_max_len above incumbent + 5 |
| 7B vs SMT-256k | 0.2436 vs 0.2548 | 7B better by 0.011 | [-0.0415, +0.0216] | 0.918 | 1 / 10 | no win: gap < 0.02, CI spans 0, ratio outside [0.97, 1.03] |

Reading: nothing resolved between the two. SMT-256k writes 6.6% fewer symbols than the ground truth (ratio 0.934), the 7B 8.2% fewer (0.918); both are outside the band. Zeus (1 seed) is at ratio 0.921, also outside it, so the band blocks every model scored under the current harness hash; older-harness rows stage1n-asconv (0.978) and stage1b.pdmx.n8000 (1.018) lie inside the band. Zeus has one seed, so no 3-vs-3 verdict against it (the rule needs 3 seeds each).

Seed 0 of the 7B row is spliced (Manager audit 2026-11-10): 624 lines re-decoded at batch 4 and 772 lines from the original run (run dir vlm.a3.lmx.s0.allbs4). Seeds 1 and 2 are full batch-4 decodes. hit_max_len compares different caps: SMT stops at 1,512 LMX tokens, the 7B at its own decode limit, so the 10 against 1 is not a like-for-like count (L-2026-11-10).

Reproduce: `.venv/bin/python eval/partg_verdict.py docs/reviews/partG_inputs_1110.json --expect docs/reviews/partG_verdict_1110.json` (exit 0 same; exit 1 numbers differ with the same ledger; exit 3 INCONCLUSIVE when the tuning ledger has grown since the json was made, regenerate it then). The tool reads each seed's result file and score.stdout. k = 5 candidate models in the tuning ledger under this harness hash (selection gain 0.036); the two oracle rows (oracle.lmx-roundtrip, oracle.kern-roundtrip) carry role marker lines and are not counted; the json records k, the ledger row count (20) and the ledger sha256. Hardware is the manifest value of each seed's training run (NVIDIA H100, all six seeds); lane and site are not verified. Decode batch SMT 48 / 7B 4 recorded (different families, not compared).
Note: harness numsyms is symbols in both scores, so predicted symbols = numsyms - gt_numsyms (first version of the code divided by numsyms directly and gave ratio 1.93, fixed before this table).
