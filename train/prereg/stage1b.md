*Names a run erased under protocol 14 on 2026-11-29 (see DECISIONS D-2026-11-29-p); dated record, not current state.*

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

## Amendments (dated; the text above is the 2026-10-22 original)
2026-10-27T08:16:39Z, written by the historical-omr session after the manager's plan check (decisions were made earlier, on the dates given):
1. "Everything else is the #28 recipe" is wrong in one point: PDMX images are padded with white rows by STAFF_PAD 1.4 (train/train_smt.py) before the resize to height 256, so staff-line gaps match the dev set (11.8 px vs 8.5 px). Decided 2026-10-25 by the historical-omr session after the outside reader (opus-auditor) measured the gap; the first jobs 167979-81 were stopped and all 9 runs were resubmitted with it (code: git fedd6325, train_smt.py md5 3952d8dd). Same in all three arms. #28 (olimpic-synthetic) is unaffected.
2. W&B logging was off in all 9 runs (manifest wandb: off), not on as the Compute section says. Reason: the Linz jobs had no wandb package (first jobs died on it). Decided 2026-10-25 by the historical-omr session; per-run numbers are in the manifests and metrics.jsonl.
3. Scored with eval/harness.py hash a54b911a7e2d358b (frozen). The confirm tier was scored once, 2026-10-27T05:06:01Z, for the 32,000-line seed-0 checkpoint (sha256 0993eca2...), not for a "best arm"; the best-arm rule had no clear winner between 16,000 and 32,000, so the largest arm was chosen. Decided by the historical-omr session.
4. Manifests record code_commit 4cbe24a5 (Linz clone HEAD), which lacks STAFF_PAD. The code that ran is identified by the md5 above; results/stage1b_table.md states this.
5. Compute: the 9 runs took 9.41 GPU-h on H100 (cap 20), 1.33e18 FLOPs.


## Addendum 2026-11-27 (written after the runs; the text above is unchanged)
The stage 1b scores in data/eval/results/stage1b.pdmx.n8000, n16000 and n32000 (starts s0-s2) are scores under the superseded scoring-code hash a54b911a7e2d358b. No run manifest sits in data/runs; the checkpoints of 8 of the 9 runs are at Linz (train/runs/stage1b.pdmx.n*.s*/last.pt, 126 MB each; n32000.s0 is not there). They are not rescorable on this machine and must not be shown beside scores under the current hash 47ede4e5f495926e.
