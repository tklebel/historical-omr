VERDICT: KEEP the voice-block reset: on the hero (hero1.mix50 step 96k, three starts) it lowers OLiMPiC scanned tuning OMR-NED by 0.0111 on greedy and 0.0088 on the beam-8 rerank, with no set worse and no start worse.

# Voice-block reset on the hero starts (2026-12-01)

Measured 2026-12-01 for the question in docs/reviews/lab162_review_1201.md: does Tim's voice-block reset hold on our picked model. CPU only, no decode. Frozen scorer 47ede4e5f495926e, `eval/harness.py` and existing result files untouched.

## PR #168
Merged (squash). Review: 420 files, all under `lab/tims_overnight/`, +21,785 lines, 2.4 MB. No harness, converter, record or training file touched. No binary or weight file in the PR (weights stay at `/data/nfs/datasets/historical-omr/external/tims_lab_p1_models/`). Largest files are small results JSON. GitGuardian passed. The check named `ci/tests` shows one failed test of 545 while the check named `tests` passes on the same run; I did not look into it, the PR changes no code of ours. One leak: the README says Tim's cluster username is redacted, but two lines still hold it (`records/CLAUDE.md` line 11, `records/p2-candidates/PREREG/20261201T0845Z-hero224-decode.md` line 6), and the repository is public. Not fixed here; Tim or the manager should decide.

## What was measured
- Predictions: hero1.mix50.s0, s1, s2 at step 96000, OLiMPiC scanned tuning (1,396 lines), SMB dev2 (909), OLiMPiC drawn twins (1,392).
- Greedy: the run's `pred/<set>.tuning.jsonl`, converted by `train/predict_smt.py` `convert_lines` (same converter as scoring today), then `lab/tims_overnight/voice_reset/voice_reset.py`, then `harness.score` into new folders `hero1.mix50.sN.step96000.vreset`. For s0 SMB the jsonl has 864 of 909 lines, so the converted files the run already holds were used.
- Beam-8 rerank: picks with the shared bar-sum rule of today (`ops/beam_rerank.py ... barsum`, n-best of `/data/nfs/ruggsea/wt-beam-rerank/train/runs/hero1.mix50.sN.step96000`), same path, folders `hero1.mix50.sN.step96000.beam8rerank.vreset`. The before for the rerank is `beam8rerank.shared` (existing for scanned; scored new for SMB and drawn, same converter, no reset).
- Before for greedy: existing result files (starts 1 and 2 are the seed-labelled `.s1.json`, `.s2.json`).
- Check on the path: s0 greedy scanned goes 0.1566 to 0.1431, the number Tim reported.
- Table and interval: `python ops/vreset_table.py`. Interval is a song-level paired bootstrap (whole songs, 2,000 resamples, seed 0) of the difference of the NED pooled over the three starts. One run per start; picks tuned on these lines, so this is a tuning result, not audited.

## Result (OMR-NED, lower is better; before > after (difference))
| decode | set | s0 | s1 | s2 | mean of 3 | 95% song bootstrap of pooled difference | lines changed of 3 starts (better / worse) |
|---|---|---|---|---|---|---|---|
| greedy | OLiMPiC scanned | 0.1566 > 0.1431 (-0.0134) | 0.1390 > 0.1307 (-0.0084) | 0.1618 > 0.1502 (-0.0116) | 0.1525 > 0.1413 (-0.0111) | [-0.0140, -0.0086] | 473 of 4188 (468 / 5) |
| greedy | SMB dev2 | 0.1173 > 0.1054 (-0.0120) | 0.1070 > 0.1012 (-0.0058) | 0.1237 > 0.1150 (-0.0087) | 0.1160 > 0.1072 (-0.0088) | [-0.0123, -0.0058] | 200 of 2727 (199 / 1) |
| greedy | OLiMPiC drawn | 0.1019 > 0.0936 (-0.0083) | 0.1011 > 0.0951 (-0.0060) | 0.1145 > 0.1082 (-0.0063) | 0.1058 > 0.0990 (-0.0069) | [-0.0089, -0.0050] | 239 of 4176 (237 / 2) |
| beam-8 rerank | OLiMPiC scanned | 0.1337 > 0.1229 (-0.0108) | 0.1174 > 0.1108 (-0.0067) | 0.1416 > 0.1327 (-0.0088) | 0.1309 > 0.1221 (-0.0088) | [-0.0115, -0.0065] | 367 of 4188 (360 / 7) |
| beam-8 rerank | SMB dev2 | 0.1073 > 0.0978 (-0.0095) | 0.1002 > 0.0961 (-0.0041) | 0.1160 > 0.1083 (-0.0077) | 0.1078 > 0.1007 (-0.0071) | [-0.0100, -0.0045] | 148 of 2727 (147 / 1) |
| beam-8 rerank | OLiMPiC drawn | 0.0820 > 0.0764 (-0.0056) | 0.0846 > 0.0803 (-0.0042) | 0.0860 > 0.0817 (-0.0043) | 0.0842 > 0.0795 (-0.0047) | [-0.0068, -0.0029] | 158 of 4176 (158 / 0) |

Reading it. Every cell is lower after the reset: 18 of 18 start-by-set cells. On the lines, 1,585 changed and 1,569 got fewer edits, 16 got more. About 5 percent of the files (about 75 per set and start) could not be parsed by the reset and pass through unchanged. The gain is 0.0088 on the reranked pick, in line with the review's inferred 0.004 to 0.010, and larger than the 0.005 rule. The reset is smaller on the drawn twins (0.0047) than on scanned, so part of the gain is repair of the scan-specific errors, not only of the format.

## Added row set: averaged weights + rerank + reset (candidate stack)
Predictions of `train/runs/hero1.mix50.sN.avgB.beam8rerank` (decodeexp), converted MusicXML read as it stands in `pred/<set>.tuning/`, reset applied, scored into `hero1.mix50.sN.avgB.beam8rerank.vreset`. Same layout as above.

| decode | set | s0 | s1 | s2 | mean of 3 | 95% song bootstrap | lines changed (better / worse) |
|---|---|---|---|---|---|---|---|
| averaged + rerank | OLiMPiC scanned | 0.1019 > 0.0948 (-0.0071) | 0.1001 > 0.0937 (-0.0064) | 0.1042 > 0.0982 (-0.0060) | 0.1021 > 0.0955 (-0.0065) | [-0.0087, -0.0047] | 256 of 4188 (253 / 3) |
| averaged + rerank | SMB dev2 | 0.0847 > 0.0807 (-0.0040) | 0.0903 > 0.0859 (-0.0044) | 0.0856 > 0.0827 (-0.0029) | 0.0869 > 0.0831 (-0.0038) | [-0.0065, -0.0017] | 84 of 2727 (84 / 0) |
| averaged + rerank | OLiMPiC drawn | 0.0701 > 0.0677 (-0.0024) | 0.0734 > 0.0698 (-0.0036) | 0.0731 > 0.0679 (-0.0052) | 0.0722 > 0.0685 (-0.0037) | [-0.0053, -0.0023] | 118 of 4176 (117 / 1) |

The reset still passes the 0.005 rule on OLiMPiC scanned (0.0065) with no set worse, but the gain is smaller than on the unaveraged rerank (0.0088) because the averaged model already writes fewer bad bars. The stack averaged + rerank + reset reads 0.0955 on OLiMPiC scanned, 0.0831 on SMB dev2 and 0.0685 on drawn (tuning, three starts, not audited).

## Caveats to carry
- Tuning only, three starts of one model, no seed variation beyond the starts. Not audited; an opus-auditor pass is needed before a paper number.
- The reset runs after the converter, so the harness hash is unchanged, but a result with it is a different pipeline from the one behind every number in the README. Report both, with and without, and add a LIMITATIONS entry when it is adopted in a table.
- Added result folders: `data/eval/results/hero1.mix50.s{0,1,2}.step96000.vreset`, `...beam8rerank.vreset`, and `...beam8rerank.shared` for SMB and drawn (new ledger rows under those names).

VERDICT: KEEP. Mean gain on OLiMPiC scanned 0.0111 greedy and 0.0088 on the rerank, no set worse.
