*Names a run erased under protocol 14 on 2026-11-29 (see DECISIONS D-2026-11-29-p); dated record, not current state.*

# Stage 1c: does making clean training lines look like scans lower the error on real scanned lines?

Written 2026-10-30T12:53:59Z, before any stage 1c run exists. Issue #33. Parents: #32 (stage 1b, same model and recipe, 8,000-line arm is the baseline), #28, #27. Status: READY 2026-10-30 (issue #33, degradation code and tests, input audit train/prereg/stage1c_input_audit.md with outside reader done). Queues jobs/queue_stage1c.card0.txt (1c-a) and card1.txt (1c-b) on hel cards 0 and 1 from 18:00Z via jobs/hel_start_1c.sh; earliest other lane was MUSICA Linz 11-01 (pick-lane 2026-10-30T14:5xZ).

## Question
Stage 1b showed that more clean PDMX lines help from 8,000 to 16,000 and are flat after (NED 0.8234, 0.7809, 0.7755, n=3 each, 40,000 steps). With the line count held at 8,000 and the steps held at 40,000, does changing how the training images look (scan-style degradation) lower NED on OLiMPiC scanned tuning-dev more than adding lines does?

## Hypothesis (falsifiable)
The mean NED over 3 seeds of arm 1c-a (8,000 lines, scan-style degradation) is lower than the 1b-8k mean (0.8234) by more than the 1b-8k seed standard deviation (0.0154). The mean of 1c-b is lower than 1c-a by more than the larger of the two seed standard deviations.

## Arms and runs (6 runs)
| arm | data | lines | degradation | steps x batch | seeds |
|---|---|---|---|---|---|
| 1b-8k (existing, not rerun) | pdmx-piano-norm | 8,000 | none (SMT augmentation only) | 40,000 x 16 | 0, 1, 2 |
| 1c-a | pdmx-piano-norm | 8,000 (the 1b-8k selection) | page look: paper tone and stains, uneven ink, ink bleed, scan blur, JPEG, small rotation, ink from neighbouring systems clipped at the top and bottom | 40,000 x 16 | 0, 1, 2 |
| 1c-b | pdmx-piano-norm | 8,000 | 1c-a plus printed text next to the staff: lyric-like words below, tempo and dynamics words above, a cut-off staff above | 40,000 x 16 | 0, 1, 2 |

Everything else is the stage 1b recipe including STAFF_PAD 1.4, greedy decoding and the frozen eval/harness.py (hash a54b911a7e2d358b). The degradation changes the image only, never the target. Same 8,000 lines in every arm, so any change is from how they look. Degradation strength is drawn per example from fixed ranges written in docs/CONSTANTS.md (to be added before the first run, with ops/check_plan_constants.py extended and shown failing once).

## Stop-token item carried from 1b (diagnosis, not a recipe change)
Measured 2026-10-30 on stage1b.pdmx.n32000.s2 tuning predictions: 89 of 1,396 lines hit the 1,512-token cap, and those lines are repetition loops (distinct-token share 0.07 against 0.39 for lines that stopped). So the item is a decoding loop, not a missing stop symbol in training (training targets end in <eos>, train_smt.py line 134). Decision: the decoding rule stays as in 1b (greedy, cap 1,512) so 1c is comparable; every table reports both NED columns and cap hits per run, as in 1b. A repeat guard is tested after the table is filled, on saved checkpoints, as a separate decode of the same models, never mixed into the table.

## Metric and dev set
OMR-NED, same as 1b: tuning-dev 1,396 lines. Confirm tier scored once, for seed 0 of the better 1c arm, only after the table is filled.

## Read-out (fixed now)
- Per arm mean and standard deviation over 3 seeds, shown as n=3. One figure: NED (down is better) for 1b-8k, 1c-a, 1c-b, 1b-16k, 1b-32k with seed points. One generated table with train tokens, GPU-h, FLOPs from manifests.
- If 1c-a beats 1b-8k by more than its seed sd: scan-likeness is a lever. If 1c-a also beats 1b-32k mean (0.7755), it is a bigger lever than 4x the lines. Otherwise: "no effect of page look at this step budget".
- Stage 1b referee note: 1b-16k and 1b-32k differ by less than one sd, so the line-count comparison above uses 1b-8k only.

## Compute
Each job logs train tokens, generated tokens, GPU-h, FLOPs, hardware, lane, job id, code md5. 1b cost 1.01 to 1.07 GPU-h per run, so about 6.5 GPU-h for 6 runs. Cap 10 GPU-h. Lane by bin/pick-lane.sh at submit time. W&B off on lanes without it, stated per manifest.

## Kill criteria
- Stop after seed 0 of both arms if both seed-0 NED are above 0.9.
- Stop if more than 5% of decoded lines fail to convert to MusicXML.
- No run starts without the open issue, the input audit (train/prereg/stage1c_input_audit.md) with its outside reader result, and tests that were shown failing.

## Amendments
(none yet)
