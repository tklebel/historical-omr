# Stage 1b: does more clean piano data help on real scanned lines?

Written 2026-10-22T08:53:49Z, before any stage 1b run exists. Parents: #28 (stage 1 data recipe, same model and recipe), #27 (teacher numbers on the dev lines).

## Question
With the number of optimizer steps held fixed, does training the same small model on 8,000, 16,000 or 32,000 clean Verovio-rendered piano lines from PDMX lower the error on real scanned piano lines (OLiMPiC scanned dev)?

## Hypothesis (falsifiable)
NED on scanned tuning-dev falls with line count: the 32,000-line mean over 3 seeds is lower than the 8,000-line mean by more than the seed standard deviation of the 8,000-line runs.

## Arms and runs (9 runs)
| arm | data | lines | steps x batch | seeds |
|---|---|---|---|---|
| 1b-8k | pdmx-piano-norm | 8,000 | 40,000 x 16 | 0, 1, 2 |
| 1b-16k | pdmx-piano-norm | 16,000 | 40,000 x 16 | 0, 1, 2 |
| 1b-32k | pdmx-piano-norm | 32,000 | 40,000 x 16 | 0, 1, 2 |

Everything else is the #28 recipe: SMT d_model 256, 8 decoder layers, from scratch, AdamW lr 1e-4, bf16, SMT augmentation only, images height 256, greedy decoding, ekern to MusicXML by train/kern_target.py. Steps are the same in every arm (the #28 8k-line budget, about 1.9e17 FLOPs per run), so more lines means fewer epochs (80, 40, 20), not more compute.
Command per run: python train/train_smt.py --recipe pdmx-piano-norm:1 --lines N --seed S --steps 40000 --issue 32 --group stage1b --out train/runs/stage1b.pdmx.nN.sS
Data: data/datasets/pdmx-piano-norm (80,002 PDMX piano lines built 10-21; 1-track scores only, at most 8 barlines per line, G6 leak check and work exclusion applied by train_smt.py select(); about 56,307 lines usable, so 32,000 fits).

## Metric and dev set
OMR-NED from the frozen eval/harness.py on OLiMPiC scanned tuning-dev (same as #28). Confirmation-dev (olimpic-scanned tier confirm) is scored once, for the best arm's seed-0 checkpoint, after the table is filled.

## Read-out (fixed now)
- Per arm: mean and standard deviation over the 3 seeds, always shown as n=3.
- One figure: NED (down is better) against training lines (log axis), seed points and mean line. One table: arm, lines, seeds, NED, train tokens, GPU-h, FLOPs (generated from train/runs/*/manifest.json).
- Positive result: hypothesis as written. Otherwise the report says "no effect of line count at this step budget".
- Comparison with stage 1c (scan-style degradation, 8k lines): if 1b-32k beats 1c(b) by more than the seed standard deviation, data size is the lever; if not, scan-likeness is.

## Compute
Logged by each job: train tokens, generated tokens, GPU-h, estimated FLOPs, hardware, lane, job id, code commit; W&B entity ruggero, project historical-omr. Measured on #28: 0.79 GPU-h per 40,000-step run (manifest of stage1-data-recipe.olimpic-syn.n8000, Blackwell card), so about 7 GPU-h for 9 runs. Cap: 20 GPU-h.
Lane chosen at submit time by ~/claude-code-config/bin/pick-lane.sh.

## Kill criteria
- Stop after seed 0 of all three arms and report, if every seed-0 NED on tuning-dev is above 0.9.
- Stop if more than 5% of decoded lines fail to convert to MusicXML.
- No run starts without this issue open and W&B logging in train_smt.py.
