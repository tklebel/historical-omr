*Names a run erased under protocol 14 on 2026-11-29 (see DECISIONS D-2026-11-29-p); dated record, not current state.*

# Stage 2, part F, arm (c) as the plan defines it: kern for 2/3 of the steps, then LMX (SMT from scratch)

Written 2026-11-01T08:15:44Z, before any run of this arm exists. Issue #34. Definition from train/prereg/stage2_table.md:34 (Part F, format (c)): "kern, then LMX for the last third of the steps (same images, new targets; the output layer is extended for the small models, same total steps)". Ruggero 2026-10-30: "can we do pretraining in kern and postrain in musicxml? or lmx?". This replaces my earlier reading (kern + `<sep>` + LMX in one sequence, stage2_format_both.md), which the manager's plan-fidelity review of 2026-11-01 showed was not the plan's arm (c). That run stays in the table as an extra row, labelled so. I should have asked instead of reading the ambiguity myself.

## Question
Same images, same 8,000 lines, same model, same 40,000 steps x 16. Does training on kern targets for steps 0-26,666 and on LMX targets for steps 26,667-39,999 give a lower OMR-NED on the 1,396 OLiMPiC scanned tuning-dev lines than LMX for all 40,000 steps?

## Runs (3)
| arm | data | lines | targets by step | vocabulary | seeds |
|---|---|---|---|---|---|
| F-c | olimpic-synthetic-lmx (carries both the ekern and the lmx field; its ekern equals olimpic-synthetic-norm for all 8,000 ids) | 8,000, minus lines over 1,512 tokens in either format (14) | kern for step < 26,667, LMX from step 26,667 | vocab_both.json (400 tokens, shared with the extra row) | 0, 1, 2 |

Same optimizer, learning rate and batch as the other arms. The output layer is the 400-token one from step 0 (the LMX outputs get only softmax and weight-decay gradient until the switch). Line order and the image batches equal those of the kern row at every step (same 7,986 lines); they differ from the LMX row, which keeps 8,000 lines and so shuffles differently (outside reader). Order of lines and augmentation are keyed by (seed, step), so a resume replays the same targets. Decoding and scoring read the LMX output through lmx_to_musicxml(strict=True), as for F-lmx.

## Input audit
train/prereg/stage2_input_audit.md (six parts, outside reader included).

## Read-out (fixed now)
Per arm mean and standard deviation over 3 seeds (n=3), NED (down is better), failed lines, training lines dropped, decoded lines at the cap, target tokens, GPU-h, in results/stage2_format_table.md next to kern, LMX and the extra row. Tuning-dev only; confirm tier not touched.
- F-c below F-lmx by more than the larger seed sd: kern pretraining then LMX post-training is the better format for SMT scratch, and it is the format used for the SMT pretrained and Transcoda rows (plan: a and c).
- Otherwise: no gain over LMX throughout.
Kill: stop a seed if its NED on the 1,396 lines is above 0.9 after the run, or more than 5 percent of decoded lines fail to convert (stage2_table.md kill criteria).

## Amendment 2026-11-03 (DECISIONS D-2026-11-03-a)
olimpic-synthetic train.jsonl was rebuilt with the fixed kern converter (482 of 14,390 lines change ekern; ids, images and LMX targets unchanged; eval sets and harness hash a54b911a7e2d358b untouched). The kern, both and kern-lmx arms are rerun on it as run names format2.* (group stage2-format2), 3 seeds, same lines, steps and seeds; the LMX arm is not rerun. The 11-02 rows stay in results/stage2_format_table.md labelled "old targets".
