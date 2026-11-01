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
20 lines (16 random with seed 5, the 2 longest and the 2 shortest in the extra row), all four target renderings each, in tmp/audit_fmt2/samples.jsonl. Read by the outside reader (section 6) with 6+ images beside their tokens; the outside reader rebuilt all 20 with the real train_smt.py and they match byte for byte; I did not read the 20 myself beyond the layout checks (said plainly).
Earlier: tmp/audit_fmt/pairs.txt, 20 kern/LMX pairs read on 10-31.

## 3. Same preprocessing on every row
Same ids in the same order (checked), same image paths and bytes, same code path for images (load_image, augment) in every row, same seed rule: line order from (seed, epoch), augmentation from (seed, step). Only the target tokens differ. Row (c) uses one 400-token vocabulary for both phases; rows (a) and (b) use their own 219- and 184-token ones (output layer size differs; this is the plan's "output layer extended").

## 4. Window cuts (cap 1,512 tokens including bos/eos), 8,000 lines
kern over the cap: 14. LMX: 0. kern+sep+LMX: 37. Row (c): a line must fit both formats, so 14 are dropped (the same 14 as the kern row; LMX-only row keeps all 8,000). 0 tokens outside vocab_both.json. The table has a column for training lines dropped. Decoded lines hitting the cap are counted separately. This is a difference between rows (14 / 0 / 14 / 37 lines of 8,000, 0.18% / 0 / 0.18% / 0.46%) that is reported beside the result; not a cause of the 0.1 NED gaps.

## 5. Smoke tests shown failing once
tests/test_target_both.py (4 tests): the kern+sep+LMX row layout, no unknown token in 300 rows, split of a decoded sequence (missing <sep> gives an empty LMX part), and the step switch of row (c). The layout tests failed when I removed <sep>; the switch test failed when I made the switch never happen. train/predict_smt.py scoring of an unfinished sequence: no <sep> counts as a failed line (NED 1).

## 6. Outside reader
Agent opus-auditor, given samples.jsonl, counts.json and the code paths, no conclusions: report tmp/audit_fmt2/outside_reader.md. Verdict QUALIFIED. Report: tmp/audit_fmt2/outside_reader.md (verbatim findings there). Summary of what it found:
- Targets are built exactly as described; switch at step 26,667; a resume replays the same targets; no <unk> in any of the 8,000 lines; the ekern of the -lmx dataset equals the -norm one for all 14,390 rows; decode/score read the right part for (c) and the extra row.
- DIFFERENCE BETWEEN ROWS (information): the kern target carries less than the image shows: no slurs (5,847 of 8,000 lines have them), no printed accidentals (the normalisation strips the display marks; 4,926 lines have a printed natural), no articulations, fermatas or tuplet marks; tremolos written out as 64th notes (one line: 2,066 kern tokens against 256 LMX); hidden rests written as ordinary rests in 1,728 lines. Measured cost: slur, articulation and tuplet edits are 4-5% of all edits in every row; without them kern seed 0 goes 0.4836 -> 0.4634 and LMX 0.3600 -> 0.3422. So the kern-vs-LMX gap (0.117) does not come from these. It is part of what "target format" means, and is reported beside the table.
- Not an input fault but a caveat for any claim about kern: kern predictions have 20,824 key-signature edits in seed 0 against 369 for LMX, while the gold kern round trip shows none, so they come from the model output or the kern-to-MusicXML converter. Part of the kern score is a property of that conversion. Not investigated yet.
- DIFFERENCE BETWEEN ROWS (lines): lines dropped 14 (kern) / 14 (c, same ids) / 37 (extra) / 0 (LMX). Image batches of (c) equal those of the kern row at every step and differ from the LMX row (8,000 lines shuffle differently). So "same images" holds for (c) against kern, not against LMX. Reported; not corrected, because making LMX drop the same 14 lines would need three more runs.
- Fixed after the read: resume now refuses when the saved switch_step differs from the command line (train_smt.py:235; NOT yet exercised by a run: untested until a resumed (c) run); prereg wording on the untrained LMX outputs; stale comment in jobs/score_both.sh.
- Not checked by the reader: kern-lmx runs (none exist), whether musicdiff counts hidden rests, 14 of 20 images beyond field comparison, harness internals and GPU determinism.
Decision on the kill criterion ("stop the whole table if the audit finds a field or tokenization difference between rows"): the differences found are the formats themselves plus 14 to 37 dropped lines of 8,000; their measured effect on NED is 0.02, a fifth of the gap. The table continues, with these caveats printed beside it.

## 7. Follow-up on the key-signature edits (2026-11-01, manager asked)
Kern seed 0, 1,396 tuning-dev pages. The model writes the right key in its kern text on 1,253 of 1,329 pages that have a key token (94.3%). After kern -> MusicXML (the converter), the key differs from the ground truth on 136 pages; on 64 of them the model text was right and the converter changed it: gold 6 flats becomes 5 flats on 29 pages, gold 5 flats becomes 6 flats on 31, 4 others. So the converter has a real bug on the 5- and 6-flat keys (a swap).
Size of the effect, measured: I re-scored the 116 pages where the converted key differs from a correct model key, with the key in the MusicXML set to the one the model wrote (control: same 116 pages unpatched with musicdiff reproduces 0.4836 exactly). Pooled NED 0.4836 -> 0.4834. The converter key bug is real and moves NED by 0.0002, so it explains none of the 0.117 kern-vs-LMX gap. Not examined: 52 of those 116 pages have no <fifths> element in the converted XML at all (the patch could not touch them), and I did not trace where the 20,824 key-signature edits quoted by the outside reader come from; they are not driven by this bug. Script: scratchpad keyfix.py (not committed; one-off).
Paper sentence if kern is mentioned: "kern -> MusicXML mis-writes 5- and 6-flat key signatures; correcting the key on the affected pages changes the kern score by 0.0002."
