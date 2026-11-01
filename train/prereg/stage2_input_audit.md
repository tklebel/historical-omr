# Stage 2 input audit (part F, SMT scratch rows; issue #34)

Written 2026-11-01T08:16:07Z, LATE: stage2_table.md:58 requires it before the first job, and nine runs (kern x3, LMX x3, kern+sep+LMX x3) went ahead without it. Those three prereg files carry partial audits (stage2_format.md, stage2_format_both.md). This file is the full audit, done before any run of the plan's arm (c) (stage2_format_c.md) and covering all four rows. If the outside reader finds a difference between rows, the kill criterion "stop the whole table" applies to the nine earlier runs too.

Rows: (a) kern; (b) LMX; (c) kern for steps 0-26,666, LMX for 26,667-39,999 (plan arm c); extra: kern + <sep> + LMX in one sequence. Data: the first 8,000 lines of olimpic-synthetic-lmx (kern rows use olimpic-synthetic-norm).

## 1. Field fate (every field of a training row)
Fields of one row (counts.json): id, score, image, ekern, lmx, lmx_tokens, source.
- id: used for selection (sorted, shuffled with seed 0), leak and work exclusions (train/leak_check_lines.py, olimpic_work_exclusion.py), never shown to the model.
- score: path of the source score; not used in training.
- image: the only model input (grey, height 256, width at most 4,096, staff padding 1.0 for this source, no ageing in these rows). Same path for all 8,000 ids in the norm and lmx sources; 200 sampled files have identical bytes.
- ekern: target of rows (a), (c) first phase, extra row first part. Identical text in the norm and lmx sources for all 8,000 ids (checked).
- lmx: target of rows (b), (c) last phase, extra row second part.
- lmx_tokens: a count, not used in training. source: used only for the staff padding table.

## 2. Rendered inputs read end to end
20 lines (16 random with seed 5, the 2 longest and the 2 shortest in the extra row), all four target renderings each, in tmp/audit_fmt2/samples.jsonl. Read by the outside reader (section 6) with 6+ images beside their tokens; my own reading of the same file: [TO BE FILLED AFTER THE READ].
Earlier: tmp/audit_fmt/pairs.txt, 20 kern/LMX pairs read on 10-31.

## 3. Same preprocessing on every row
Same ids in the same order (checked), same image paths and bytes, same code path for images (load_image, augment) in every row, same seed rule: line order from (seed, epoch), augmentation from (seed, step). Only the target tokens differ. Row (c) uses one 400-token vocabulary for both phases; rows (a) and (b) use their own 219- and 184-token ones (output layer size differs; this is the plan's "output layer extended").

## 4. Window cuts (cap 1,512 tokens including bos/eos), 8,000 lines
kern over the cap: 14. LMX: 0. kern+sep+LMX: 37. Row (c): a line must fit both formats, so 14 are dropped (the same 14 as the kern row; LMX-only row keeps all 8,000). 0 tokens outside vocab_both.json. The table has a column for training lines dropped. Decoded lines hitting the cap are counted separately. This is a difference between rows (14 / 0 / 14 / 37 lines of 8,000, 0.18% / 0 / 0.18% / 0.46%) that is reported beside the result; not a cause of the 0.1 NED gaps.

## 5. Smoke tests shown failing once
tests/test_target_both.py (4 tests): the kern+sep+LMX row layout, no unknown token in 300 rows, split of a decoded sequence (missing <sep> gives an empty LMX part), and the step switch of row (c). The layout tests failed when I removed <sep>; the switch test failed when I made the switch never happen. train/predict_smt.py scoring of an unfinished sequence: no <sep> counts as a failed line (NED 1).

## 6. Outside reader
Agent opus-auditor, given samples.jsonl, counts.json and the code paths, no conclusions: report tmp/audit_fmt2/outside_reader.md. [RESULT TO BE PASTED]
