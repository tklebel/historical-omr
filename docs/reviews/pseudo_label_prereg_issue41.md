Does adding machine-transcribed scanned pages to the synthetic training lines lower the error on real scanned lines, compared with adding the same number of extra synthetic lines? Plan: docs/reviews/pseudo_label_ablation_plan_1124.md. Written before any result. Release rule behind it (Manager 2026-11-24): the transcriptions are released only if this table shows a gain and a cold audit passes.

## Hypothesis
Arm 2 (synthetic + accepted machine-transcribed scan lines) has lower tuning-dev OMR-NED than arm 3 (synthetic + the same number of extra synthetic lines) and than arm 1 (synthetic only). Null: no difference, or worse.

## Recipe (identical in every arm)
- SMT from scratch, train/train_smt.py, recipe scratch-v1c-train8000 (8,000 synthetic OLiMPiC lines), LMX target, 40,000 steps, same augmentation, same vocabulary rule, fixed steps. Teacher for arm 2: the best synthetic-only model at the time (the 8,000-line LMX model now); its training lines are open-tier or CC BY-SA OLiMPiC lines only.
- Arm 1: synthetic only. This is the LMX arm of the F2 format table (#37); its runs are reused if they are on the same card type and rescored under harness hash 47ede4e5 (ledger T154); otherwise 3 new runs on the same lane as arms 2 and 3.
- Arm 2: 8,000 synthetic + N accepted machine-transcribed scan lines. Arm 3: 8,000 synthetic + N extra synthetic lines (same renderer, not in the 8,000, no test overlap). N = min(8,000, accepted lines). N is fixed by T163 (200-page measurement) before arm 2 or arm 3 starts; arm 1 needs no N.
- Scan pages: public-domain-mark pages of the 240,378-page pool only (bsb_mdz, internet_archive, slub-oai), never a test or tuning source; accepted = passes the pseudo-label leak check (PSEUDO_LABEL_SYM_THRESHOLD 0.25, D 2026-10-13) and the length/format filter.
- n = 3 random starts (0, 1, 2) per arm.

## Metric, test and rule
- OMR-NED from the frozen harness (eval/harness.py, hash 47ede4e5). Tuning sets, said aloud as tuning sets: OLiMPiC scanned tuning-dev (1,396 lines) and dev2 (PRAIG/SMB). No sealed set is scored.
- Rule: arm 2 beats arm 3 only if the mean over 3 starts is lower and the gap exceeds the larger spread (sd) of the two arms; otherwise no gain is claimed and the transcriptions are not released. A gain over arm 1 alone is reported but does not pass the rule (it could be only more data).

## Kill rules
- T163 (200 pages): if fewer than 2% of lines are accepted, or the error on a 100-line read sample is above 50%, stop: no arm 2, no release; arms 1 and 3 are not run for this question.
- If arm 2 training loss does not fall within 2,000 steps, fix before the other starts.

## Compute
About 1.1 h per run on the 8,000-line recipe (notes 64-72 min); arms 2 and 3, 6 runs, about 6.6 H100-h; arm 1 about 3.3 H100-h only if not reused. Lane by bin/pick-lane.sh, fresh A07 stamp before submit, free queue only, never callisto GPUs before January. Transcription of the pages is separate and not yet measured.

## Table shape (fixed now)
| arm | extra lines N | starts | tuning-dev NED mean (sd) | dev2 NED mean (sd) | GPU-h |
|---|---|---|---|---|---|
| 1 synthetic only | 0 | 3 | | | |
| 2 + machine transcriptions | N | 3 | | | |
| 3 + extra synthetic | N | 3 | | | |
plus the accepted share, the error on the 100-line read sample, the teacher model hash and date.

## Parents
#37 (F2 format table), #38 (F3). Ledger: T31, T162-T165.
