# RECIPE: the fixed way we train, decode and judge (docs/PROTOCOL.md section 4)

Written 2026-11-28 from what the runs in `docs/EXPERIMENTS.md` already used, before any run of the hackathon. It changes only by a DECISIONS entry; after a change every earlier result is re-judged (section 14). Scores: OMR-NED on OLiMPiC scanned tuning-dev (1,396 lines), lower is better, scoring-code hash 47ede4e5f495926e.

## Small model (SMT from scratch, `train/train_smt.py`)
| item | value | reason / evidence |
|---|---|---|
| model | SMT, 10.9 M parameters, d_model 256, 8 decoder layers | plan docs/reviews/beat_homr_plan_1124.md ("common to every run") |
| data | `olimpic-synthetic-lmx:1`, first 8,000 lines, `data_ids_sha` recorded in every manifest | the 8,000-line set of issue 28 and its successors; line-order and augmentation seeded by (seed, step), so a resume replays |
| target | LMX (`--target lmx`), up to 1,512 tokens per line, picture height 256, width up to 4,096 | F2 (issue 33, n=5): LMX 0.3396 against kern 0.4442 at 40,000 steps; F3 repeated it at 256,000 steps |
| training length | 256,000 steps, batch 16 | the 40,000 to 256,000 step change lowered the control from 0.3396 to 0.2548 (n=3). Round S3 (512,000 steps, same run continued) is read: 0.2340 (n=1, hash 47ede4e5f495926e) against 0.2617 for the same start at 256,000 steps. That is 0.028 lower, from one start, and that start was the worst of the three control starts. The plan's rule ("below 0.225: not flat; otherwise flat", docs/reviews/beat_homr_plan_1124.md line 71) does not fit this result: 0.2340 is neither. So the curve is not shown flat at 256,000, and not shown to fall either. Why rounds B and C trained at 256,000 steps: no decision text records a reason. The files show the plan rule read as "flat" above 0.225, and one 512,000-step start costs twice a 256,000-step start (about 17 against 8.4 H100-hours); treat this as unverified until the Manager says |
| optimizer and schedule | AdamW, lr 1e-4, weight decay 0.01, constant learning rate (no warm-up, no decay), gradient clip 1.0 | as coded in train_smt.py; no learning-rate sweep was run: listed as an open gap |
| precision | bf16 autocast, weights in released precision, nothing quantized | train_smt.py |
| picture look | scan damage `--age` as set per row (`none` for the control; `olimpic` for the damage rows) | issues 42 and 33 |
| decoding | greedy KV-cache decoder (`train/fast_decode.py`), maximum 1,512 tokens, picture height equal to the training height (`train/height_guard.py` refuses a mismatch); beam only as a named row (`OMR_DECODE_BEAM`) | the older loop differs by about 0.003 (decoder-path note) |
| scoring | `eval/harness.py` through the score command; one row per model in `data/eval/tuning_ledger.jsonl` | frozen file |
| checkpoints | every 2,000 steps (temp file, rename); step-0 checkpoint is not yet saved | gap against section 8: to be added after the hackathon |

## Large models
- Qwen2.5-VL-7B LoRA, LMX target, 2,000 steps, height 256 unless the row says (control mean 0.2436, n=3).
- homr transformer retrain: stage 1 with epochs 1-6, continuation to 12 of 35 planned; staff nets retrained clean (segnet done, relation nets running). Its own settings are in `jobs/musica/homr_stage1.slurm` and `homr_nets_clean.slurm`; the number is "clean" only after the relation nets and a full decode (never present epoch 6, n=1, as the clean number).

## Seeds
Three random starts for a reported number, five for a claimed gain and for the reference. One start is allowed only for a run that costs more than a tenth of the project budget (more than 52 of 520 H100-h); it is marked n=1 and the paper sentence says so. Under this rule every one-start row so far (damage S1b start 0 at 0.2249, about 13 H100-h; homr epoch 6, 0.2159; homr 0.7.1, a released program with no random start) is under-powered, not "n=1 by exception". homr 0.7.1 has no seed spread; its confirmation-part look is one scoring run.

## Reference and win margin (written now, before the hackathon runs)
- Reference: homr 0.7.1, 0.2016 on tuning-dev (n=1 scoring run; confirm part 0.2049).
- Seed spread of the small-model control: SD 0.0148 (n=3 mean 0.2548; starts 0.2708, 0.2518, 0.2419).
- Win margin M = 0.020 (larger than the SD and than the 0.015-0.02 start-to-start range in the plan).
- A model beats homr 0.7.1 when: the mean of at least 3 starts is 0.1816 or lower (0.2016 - M), every start is below 0.2016, and the song-level bootstrap interval of the paired difference against homr 0.7.1 excludes zero. A mean between 0.1816 and 0.2016 earns more starts, not a claim. A single start never claims a win.
- For a gain of a variant against its matched control: difference of means at least M, all starts agree in sign, interval excludes zero; between M/2 and M earns more starts. (The read rule of T186 for S1b, 0.2419, is the same idea at a smaller margin and stays as written there because it was fixed before its runs.)
- The confirm and sealed parts are looked at only for the final candidate (existing rule); no look here.

## Open gaps against the protocol (not decided today)
Step-0 checkpoints; a learning-rate sweep; the curve check at 512,000 steps (S3); per-group learning rates (one group); the run-check script (step 5, after 12-02).
