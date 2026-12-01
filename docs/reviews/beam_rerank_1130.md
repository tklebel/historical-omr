# Beam search plus bar-sum rerank, for the hero decode (T179, issue #53)

Worker beam-rerank, 2026-11-30. Tuning tier only (confirm and sealed not opened). Scored with the frozen harness through `train/predict_smt.py score`; ledger-named models `decode.beam8*.<base>`. One random start per base model, so every number is n=1 and under-powered for start-to-start claims.

## What was run
- Beam search: `train/beam_decode.py`, width 8, length penalty 0, no repeat guard. New: `beam_decode_nbest` keeps all 8 final hypotheses (`ops/beam_nbest.py`, GPU). Greedy references are the stored project results (round C s0 0.1967 and MuSViT s1 0.1752 on OLiMPiC scanned, reproduced from the stored files).
- Rerank (CPU, `ops/beam_rerank.py`, about 5 s per 1,396 lines, no ground truth used):
  - **Tim rule** (issue #53 text): share of bars whose every staff length equals the expected bar length (time signature in force, else the most common staff length of the line's hypotheses; a short first bar with agreeing staves counts as a pickup). Pick the highest share among hypotheses with the bar count of the beam top-1, ties by log-probability. This is `decode.beam8rerank`. Variant without the bar-count limit: `decode.beam8rerankfree`.
  - **Alina rule 1** (`ops/lmx_rewards_145.py`, copy of `train/lmx_rewards.py` on exp/138-grpo, with the dotted-tuplet fix): fewest bar_sum violations on inner bars, same bar-count limit, ties by log-probability: `decode.beam8rerankalina`.
  - **Alina rules 1 + 2a + 2b** (bar_sum + key_natural + key_redundant violations): `decode.beam8rerankkey`. Built on Alina's bar_sum, not on Tim's share. Rule 3a (ties) was not tried.
- Step 1, reproduction of Tim's s0 number. NOT reproduced to 4 decimals. Tim's `select.py` is not in the repository, so the rule was re-implemented from the issue text. Beam 8 top-1 on round C s0 gives 0.18776 (Tim 0.1877, equal up to rounding). Rerank: Tim 0.1743, mine 0.1730 (Tim rule), 0.1732 (no bar-count limit), 0.1738 (Alina rule 1), 0.1745 (with key rules). The size of the effect is reproduced; the exact digits are not, because the rule details (pickup handling, which staves count, how E is chosen) are my reading.
- Lines changed from the beam top-1 by the Tim-rule rerank:

| model | set | lines changed |
|---|---|---|
| beat2.agerender.s0 | olimpic-scanned | 197 of 1396 |
| beat2.agerender.s0 | smb-dev2 | 123 of 909 |
| beat2.agerender.s0 | olimpic-drawn | 173 of 1392 |
| musvit40k.ft.s1 | olimpic-scanned | 190 of 1396 |
| musvit40k.ft.s1 | smb-dev2 | 83 of 909 |
| musvit40k.ft.s1 | olimpic-drawn | 168 of 1392 |

## Results
Pooled OMR-NED (sum of edits / sum of symbols of both, equal to the harness `omr_ned`, asserted). Split by whether the true score has a tuplet (`<time-modification>`): 314 tuplet lines and 1,082 without on OLiMPiC scanned, same split as the other reviews. Gain = pooled(greedy or top-1) minus pooled(variant), so positive is better; interval = song bootstrap, 2,000 resamples, seed 0, paired. No conversion failures and no hit-max-len lines in any beam 8 output (checked in the score summaries).

| model | variant | set | OMR-NED | n lines | tuplet lines (n) | no-tuplet lines (n) | gain vs greedy [95% CI] | gain vs beam top-1 [95% CI] |
|---|---|---|---|---|---|---|---|---|
| round C s0 | greedy | olimpic-scanned | 0.1967 | 1396 | 0.3340 (314) | 0.1399 (1082) |  |  |
| round C s0 | beam 8 top-1 | olimpic-scanned | 0.1878 | 1396 | 0.3196 (314) | 0.1331 (1082) | +0.0089 [+0.0031, +0.0148] |  |
| round C s0 | beam 8 + bar-sum (Tim rule) | olimpic-scanned | 0.1730 | 1396 | 0.2834 (314) | 0.1269 (1082) | +0.0236 [+0.0154, +0.0334] | +0.0147 [+0.0077, +0.0231] |
| round C s0 | beam 8 + bar-sum, no bar-count limit | olimpic-scanned | 0.1732 | 1396 | 0.2834 (314) | 0.1272 (1082) | +0.0235 [+0.0153, +0.0332] | +0.0146 [+0.0075, +0.0225] |
| round C s0 | beam 8 + bar-sum (Alina rule 1) | olimpic-scanned | 0.1738 | 1396 | 0.2801 (314) | 0.1293 (1082) | +0.0228 [+0.0096, +0.0430] | +0.0139 [+0.0036, +0.0290] |
| round C s0 | beam 8 + bar-sum + key (rules 1, 2a, 2b) | olimpic-scanned | 0.1745 | 1396 | 0.2820 (314) | 0.1294 (1082) | +0.0222 [+0.0092, +0.0419] | +0.0133 [+0.0032, +0.0271] |
| round C s0 | greedy | smb-dev2 | 0.1641 | 909 | 0.2572 (171) | 0.1394 (738) |  |  |
| round C s0 | beam 8 top-1 | smb-dev2 | 0.1558 | 909 | 0.2573 (171) | 0.1289 (738) | +0.0082 [+0.0037, +0.0125] |  |
| round C s0 | beam 8 + bar-sum (Tim rule) | smb-dev2 | 0.1444 | 909 | 0.2392 (171) | 0.1192 (738) | +0.0197 [+0.0140, +0.0258] | +0.0114 [+0.0065, +0.0172] |
| round C s0 | beam 8 + bar-sum, no bar-count limit | smb-dev2 | 0.1452 | 909 | 0.2414 (171) | 0.1196 (738) | +0.0189 [+0.0138, +0.0250] | +0.0106 [+0.0058, +0.0164] |
| round C s0 | beam 8 + bar-sum (Alina rule 1) | smb-dev2 | 0.1480 | 909 | 0.2429 (171) | 0.1228 (738) | +0.0161 [+0.0114, +0.0211] | +0.0079 [+0.0041, +0.0117] |
| round C s0 | beam 8 + bar-sum + key (rules 1, 2a, 2b) | smb-dev2 | 0.1476 | 909 | 0.2433 (171) | 0.1221 (738) | +0.0165 [+0.0116, +0.0223] | +0.0083 [+0.0038, +0.0135] |
| round C s0 | greedy | olimpic-drawn | 0.1372 | 1392 | 0.2509 (314) | 0.0895 (1078) |  |  |
| round C s0 | beam 8 top-1 | olimpic-drawn | 0.1343 | 1392 | 0.2491 (314) | 0.0862 (1078) | +0.0029 [+0.0005, +0.0053] |  |
| round C s0 | beam 8 + bar-sum (Tim rule) | olimpic-drawn | 0.1198 | 1392 | 0.2102 (314) | 0.0816 (1078) | +0.0174 [+0.0099, +0.0261] | +0.0146 [+0.0071, +0.0238] |
| round C s0 | beam 8 + bar-sum, no bar-count limit | olimpic-drawn | 0.1199 | 1392 | 0.2102 (314) | 0.0818 (1078) | +0.0173 [+0.0098, +0.0269] | +0.0145 [+0.0070, +0.0231] |
| round C s0 | beam 8 + bar-sum (Alina rule 1) | olimpic-drawn | 0.1187 | 1392 | 0.2061 (314) | 0.0815 (1078) | +0.0186 [+0.0067, +0.0355] | +0.0157 [+0.0039, +0.0332] |
| round C s0 | beam 8 + bar-sum + key (rules 1, 2a, 2b) | olimpic-drawn | 0.1190 | 1392 | 0.2061 (314) | 0.0820 (1078) | +0.0183 [+0.0059, +0.0360] | +0.0154 [+0.0034, +0.0320] |
| MuSViT s1 | greedy | olimpic-scanned | 0.1752 | 1396 | 0.3402 (314) | 0.1067 (1082) |  |  |
| MuSViT s1 | beam 8 top-1 | olimpic-scanned | 0.1695 | 1396 | 0.3366 (314) | 0.1005 (1082) | +0.0058 [+0.0004, +0.0104] |  |
| MuSViT s1 | beam 8 + bar-sum (Tim rule) | olimpic-scanned | 0.1470 | 1396 | 0.2740 (314) | 0.0938 (1082) | +0.0283 [+0.0176, +0.0405] | +0.0225 [+0.0103, +0.0367] |
| MuSViT s1 | beam 8 + bar-sum, no bar-count limit | olimpic-scanned | 0.1475 | 1396 | 0.2749 (314) | 0.0941 (1082) | +0.0277 [+0.0170, +0.0396] | +0.0220 [+0.0088, +0.0374] |
| MuSViT s1 | beam 8 + bar-sum (Alina rule 1) | olimpic-scanned | 0.1576 | 1396 | 0.3039 (314) | 0.0966 (1082) | +0.0177 [+0.0079, +0.0300] | +0.0119 [+0.0028, +0.0245] |
| MuSViT s1 | beam 8 + bar-sum + key (rules 1, 2a, 2b) | olimpic-scanned | 0.1576 | 1396 | 0.3039 (314) | 0.0967 (1082) | +0.0176 [+0.0074, +0.0307] | +0.0118 [+0.0028, +0.0251] |
| MuSViT s1 | greedy | smb-dev2 | 0.1236 | 909 | 0.1910 (171) | 0.1056 (738) |  |  |
| MuSViT s1 | beam 8 top-1 | smb-dev2 | 0.1192 | 909 | 0.1961 (171) | 0.0987 (738) | +0.0044 [-0.0001, +0.0095] |  |
| MuSViT s1 | beam 8 + bar-sum (Tim rule) | smb-dev2 | 0.1064 | 909 | 0.1615 (171) | 0.0916 (738) | +0.0172 [+0.0102, +0.0253] | +0.0128 [+0.0060, +0.0213] |
| MuSViT s1 | beam 8 + bar-sum, no bar-count limit | smb-dev2 | 0.1066 | 909 | 0.1623 (171) | 0.0916 (738) | +0.0170 [+0.0104, +0.0244] | +0.0126 [+0.0062, +0.0208] |
| MuSViT s1 | beam 8 + bar-sum (Alina rule 1) | smb-dev2 | 0.1082 | 909 | 0.1625 (171) | 0.0936 (738) | +0.0154 [+0.0086, +0.0231] | +0.0110 [+0.0043, +0.0196] |
| MuSViT s1 | beam 8 + bar-sum + key (rules 1, 2a, 2b) | smb-dev2 | 0.1081 | 909 | 0.1625 (171) | 0.0935 (738) | +0.0155 [+0.0086, +0.0231] | +0.0111 [+0.0041, +0.0193] |
| MuSViT s1 | greedy | olimpic-drawn | 0.1261 | 1392 | 0.2643 (314) | 0.0679 (1078) |  |  |
| MuSViT s1 | beam 8 top-1 | olimpic-drawn | 0.1241 | 1392 | 0.2625 (314) | 0.0658 (1078) | +0.0020 [-0.0013, +0.0057] |  |
| MuSViT s1 | beam 8 + bar-sum (Tim rule) | olimpic-drawn | 0.0993 | 1392 | 0.1797 (314) | 0.0648 (1078) | +0.0269 [+0.0118, +0.0433] | +0.0248 [+0.0097, +0.0422] |
| MuSViT s1 | beam 8 + bar-sum, no bar-count limit | olimpic-drawn | 0.0995 | 1392 | 0.1797 (314) | 0.0652 (1078) | +0.0266 [+0.0109, +0.0427] | +0.0246 [+0.0089, +0.0415] |
| MuSViT s1 | beam 8 + bar-sum (Alina rule 1) | olimpic-drawn | 0.1104 | 1392 | 0.2177 (314) | 0.0647 (1078) | +0.0157 [+0.0016, +0.0371] | +0.0137 [+0.0004, +0.0340] |
| MuSViT s1 | beam 8 + bar-sum + key (rules 1, 2a, 2b) | olimpic-drawn | 0.1096 | 1392 | 0.2156 (314) | 0.0644 (1078) | +0.0166 [+0.0026, +0.0367] | +0.0145 [+0.0009, +0.0369] |

Per-line OMR-NED files for the atlas format are in `data/eval/results/decode.beam8*.<base>/<set>.tuning.json` (page_id, ed, numsyms, errors); the atlas tool (`analysis/error_atlas.py`) was not rerun on them.

## Decode time (1,396 lines, beam 8 versus greedy)
Artemis cards were shared at about 100 percent load by other jobs, so times are loose upper bounds.

| decode | seconds per 200 lines (every 7th line of OLiMPiC scanned) | per 1,396 lines, extrapolated | full run measured |
|---|---|---|---|
| greedy, round C s0 | 7.3 | 51 s | |
| greedy, MuSViT s1 | 8.5 | 59 s | |
| beam 8, round C s0 | 165 | 19 min | 24 min (OLiMPiC scanned), 16 min per 909 (SMB dev2), 20 min per 1,392 (drawn) |
| beam 8, MuSViT s1 | 158 | 18 min | 39 min (scanned, shared card), 16 min per 909 (SMB), 20 min per 1,392 (drawn) |
| rerank (CPU, any rule) | | about 5 s | |

Beam 8 costs about 20 times greedy, from decoding one line at a time with 8 hypotheses. The lines are independent, so the hero decode can be split over cards: 4 cards give roughly 5 to 10 minutes per 1,396 lines. Tim measured 5 minutes on 2 free cards.

## Reading
- Beam 8 alone is a small gain (0.002 to 0.009, interval touching zero on SMB and drawn for MuSViT). The rerank carries the gain: MuSViT s1 on OLiMPiC scanned 0.1752 greedy, 0.1695 beam top-1, 0.1470 reranked (Tim rule), interval of the gain over top-1 excludes zero on every set for both models.
- The gain is on tuplet lines (MuSViT scanned 0.340 to 0.274), where wrong-length bars are the symptom of a lost tuplet mark. Lines without tuplets also improve or stay equal (MuSViT scanned 0.1067 to 0.0938, drawn 0.0679 to 0.0648, SMB 0.1056 to 0.0916), so the condition of D-2026-11-24 (no harm on non-tuplet lines) holds on this start.
- Tim's rule beats Alina's rule 1 on MuSViT (0.1470 against 0.1576 on scanned) and ties on round C. Adding the key rules to Alina's bar_sum changes nothing (0.1576 to 0.1576 on MuSViT scanned; round C s0 0.1738 to 0.1745). The bar-count limit makes no difference (0.0002 to 0.0005).
- Limits: n=1 start per model; the rule is my reading of Tim's text; no confirm or sealed data; tuplet lines still read at 0.27 (MuSViT scanned), so the rerank removes the length errors the rule can see, not the others. Nothing in the rules uses the image or the truth.

VERDICT: decode the hero checkpoints with beam 8 plus the Tim bar-sum rerank (hypotheses with the same bar count as the beam top-1, highest share of valid bars, ties by log-probability): `ops/beam_nbest.py` then `ops/beam_rerank.py <run> <set> tuning barsum`, split over the free cards (about 20 minutes per 1,396 lines on one loaded card, 5 to 10 on four); drop the key rules, they add nothing.
