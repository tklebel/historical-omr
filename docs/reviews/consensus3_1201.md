VERDICT: KEEP the three-start consensus as the best decoding approach: OLiMPiC scanned tuning 0.0897 against 0.0955 for the full stack (gain 0.0059, no set worse), at three decodes per line.

# Consensus of three starts on the full stack (2026-12-01)

Question (Ruggero 13:04Z): is Tim's new stacking on issue #162 (P2, consensus across the three starts) better than our full stack. CPU only, frozen scorer 47ede4e5f495926e, `eval/harness.py` untouched.

Method. Inputs are our own full-stack predictions: `train/runs/hero1.mix50.s<k>.avgB.beam8rerank/pred/<set>.tuning/` with the voice-block reset applied (`lab/tims_overnight/voice_reset`). Per line the #53 rule picks the start whose output has the lowest summed musicdiff edit count to the other two outputs (ties to the lowest start). The chosen files are scored with `harness.score`. Code `ops/consensus3.py`, table `ops/consensus3_table.py` (song-level paired bootstrap, whole songs, 2,000 resamples, seed 0, of consensus minus the mean of the three single starts).

| set | s0 | s1 | s2 | mean of starts | consensus | difference | 95% song bootstrap | lines better / worse than the start mean |
|---|---|---|---|---|---|---|---|---|
| OLiMPiC scanned (1,396) | 0.0948 | 0.0937 | 0.0982 | 0.0955 | 0.0897 | -0.0059 | [-0.0087, -0.0026] | 714 / 322 |
| SMB dev2 (909) | 0.0807 | 0.0859 | 0.0827 | 0.0831 | 0.0805 | -0.0026 | [-0.0044, -0.0011] | 376 / 179 |
| OLiMPiC drawn (1,392) | 0.0677 | 0.0698 | 0.0679 | 0.0685 | 0.0656 | -0.0029 | [-0.0063, +0.0010] | 474 / 214 |

Picks (s0 / s1 / s2): scanned 821 / 356 / 219, SMB 579 / 196 / 134, drawn 1,033 / 235 / 124. Tim's figures: 0.0902 scanned, 0.0805 SMB; ours match on SMB and differ by 0.0005 on scanned.

Caveats. The consensus is one system built from three models and three decodes per line (3x compute); its number is not comparable to one start. Development lines, selection of every earlier step on them, IMSLP exposure of the encoder, one run per start, not audited. The drawn gain is inside the interval. The vote uses no truth.

VERDICT: KEEP.
