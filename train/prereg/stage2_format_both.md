# Stage 2, part F, arm (c): kern then LMX (SMT from scratch)

Written 2026-11-01T01:20:02Z, before any run of this arm exists. Issue #34. Arm (c) of the target-format column in docs/PLAN_v2.md (Ruggero 2026-10-30 via the manager: "target format (kern, LMX, kern then LMX)"). Parents: stage2_format.md (kern 0.4606, LMX 0.3440, n=3).

## Definition (my reading of "kern then LMX", decided by this session)
The target sequence of a line is its bekern tokens, then one `<sep>` token, then its LMX tokens. Same images, same 8,000 ids, same model and steps as F-lmx; only the output vocabulary (vocab_both.json, 400 tokens = bekern 219 + LMX 180 new + `<sep>`; the two vocabularies share only the 4 special tokens) and the target differ. Scoring reads the LMX part through lmx_to_musicxml(strict=True), as for F-lmx. A line without `<sep>` has an empty LMX part and counts as failed (NED 1). The kern part is not scored in this round. The other reading (train on kern, then continue on LMX) is not run.

## Question
Does writing kern first and LMX after it give a lower OMR-NED than writing LMX alone?

## Runs (3)
| arm | data | lines | target | steps x batch | seeds |
|---|---|---|---|---|---|
| F-both | olimpic-synthetic-lmx | the same 8,000 ids | kern, `<sep>`, LMX | 40,000 x 16 | 0, 1, 2 |

## Input audit (counts from the code that trains, tests/test_target_both.py, each test shown failing once on a deliberate break)
- On the 8,000 selected lines kern + LMX + 3 tokens fits the 1,512 cap for 7,963 lines; 37 (0.46%) are dropped from training, against 0 for LMX alone and 14 for kern. Reported beside the result. The train_smt.py guard (over 1% dropped = stop) holds.
- 0 of 300 checked rows have a token outside vocab_both.json.
- Median target length 571 tokens (kern 312, LMX 252), so each step trains on about 2.3x the target tokens of F-lmx; compute per run is reported (GPU-h, target tokens).
- Decoding stops at 1,511 tokens; lines that hit the cap are counted.

## Read-out (fixed now)
Mean and standard deviation over 3 seeds, n=3; NED (down is better), failed lines, lines at the cap, target tokens, GPU-h, in the stage 2 format table. Tuning-dev only; confirm tier not touched.
- F-both below F-lmx by more than the larger seed sd: kern-then-LMX is the better target.
- Otherwise: no gain over LMX alone; LMX stays.
