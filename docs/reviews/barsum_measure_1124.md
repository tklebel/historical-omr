# Do the measures add up, and does the bar-sum rerank pay (row T189)

Worker beam-rerank, 2026-12-01. hero1.mix50 at step 96,000, LMX-plus, MuSViT, OLiMPiC scanned tuning, 1,396 lines, frozen scorer, tuning tier only. Counting script: `ops/barsum_counts.py` (run from the worktree with the project venv). Rule for "a measure adds up": every staff of the measure has the length of the time signature in force (else the most common staff length of the line over its non-first bars); a short first measure whose staves agree counts as a pickup; whole-bar rests fill the bar (Tim's rule, `ops/beam_rerank.py`; durations from Alina's parser with the dotted-tuplet fix). Direction marks are removed first.

COUNTS: 909 of 5,331 measures do not add up in the greedy output (498 of 1,396 lines have at least one) / 321 of 5,306 in the true answers (183 lines; 1,392 of the 1,396 true answers could be read, 4 source files missing).

Same count on the other outputs of the same checkpoint: beam 8 top-1 873 of 5,327 (479 lines); beam 8 + rerank 686 of 5,327 (382 lines). So the true answers also fail the rule on 6 percent of measures (voices that are partial by design, rule limits), and the greedy output fails on 17 percent. The rerank removes 223 of the 588 excess failures of greedy over the truth, not all of them.

## Rerank, three starts (OLiMPiC scanned tuning, 1,396 lines, pooled OMR-NED)
| start | greedy | beam 8 top-1 | beam 8 + rerank | gain over greedy (95% song-bootstrap CI) |
|---|---|---|---|---|
| s0 | 0.1566 | 0.1533 | 0.1337 | +0.0229 (+0.0129 to +0.0342) |
| s1 | 0.1390 | 0.1411 | 0.1186 | +0.0205 (+0.0093 to +0.0340) |
| s2 | 0.1618 | 0.1591 | 0.1424 | +0.0194 (+0.0097 to +0.0333) |
| mean | 0.1525 | 0.1512 | 0.1316 | +0.0209 |

On s0 the same gain holds on SMB dev2 (0.1173 to 0.1073, +0.0100) and the drawn twins (0.1019 to 0.0829, +0.0190). Lines without tuplets do not get worse on any set (s0 scanned 0.0892 to 0.0812).

## New wrong lines (s0, scanned)
- Lines that were exactly right in the beam top-1 and are not after the rerank: **0**. Same against greedy: 0. Exactly right lines: greedy 90, top-1 92, rerank 98.
- Lines the rerank made worse than the beam top-1 (more edits): **13** of the 129 it made different in score; 116 got better, so 129 of the 146 changed lines changed their score. Lines with more non-adding measures after the rerank than before: 0.
- Against greedy: 282 lines better, 111 worse, 1,003 equal. The 111 include the effect of beam search itself, not only the rerank.

## Reading by the row's rule
The row's rule is a gain above 0.03 with no new wrong lines. The measured mean gain over greedy is 0.021 (0.019 to 0.023 per start), below 0.03, and the rerank makes 13 lines worse than the beam top-1 (none that were exactly right). Both parts of the rule are therefore not met. The gain is consistent: positive with a CI above zero on every start and every set tried, and the best start stays best.

VERDICT: DROP by the row's rule (mean gain 0.021 is below 0.03, and 13 lines get worse), as a replacement of the default decode.

Recommendation for the talk decode: keep greedy as the headline number, so every model in the tables is decoded the same way, and show beam 8 + bar-sum rerank as a separate, labelled row ("beam 8 + bar-sum rerank, no ground truth used, about 20 to 40 minutes per 1,396 lines against about 1 minute greedy") with n=3 starts and the three-set numbers above. The gain is real but smaller than the row's bar, so it should be named as a decode option, not folded into the model's score.
