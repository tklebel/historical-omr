*Names a run erased under protocol 14 on 2026-11-29 (see DECISIONS D-2026-11-29-p); dated record, not current state.*

# Stage 2, part F, first runs: does the target format matter for SMT trained from scratch? (kern vs LMX)

Written 2026-10-31T04:57:30Z, before any run exists. Issue #34 (table), Ruggero 2026-10-30 via the manager: "is kern to musicxml perfect? or does that carry risks of degradation", "or can we just train for musicxml? why not?". Parents: #33, #32. Code: `--target lmx` in train/train_smt.py and train/predict_smt.py (tests/test_target_lmx.py, 3 tests, each shown failing once on a deliberate break).

## Question
Same images, same 8,000 lines, same model and steps. Only the text the model writes differs: kern (as in stage 1b) or LMX (linearised MusicXML, Mayer et al. 2024). Which gives the lower OMR-NED on the 1,396 OLiMPiC scanned tuning-dev lines?

## Runs (6)
| arm | data | lines | target | steps x batch | seeds |
|---|---|---|---|---|---|
| F-kern | olimpic-synthetic-norm | 8,000 | bekern tokens (vocab_bekern.json) | 40,000 x 16 | 0, 1, 2 |
| F-lmx | olimpic-synthetic-lmx | the same 8,000 ids | LMX tokens (vocab_lmx.json, 184 tokens) | 40,000 x 16 | 0, 1, 2 |

Everything else is the stage 1b recipe, no page look, greedy decoding, frozen eval/harness.py (hash a54b911a7e2d358b). Scored with the same scorer: kern through ekern_to_musicxml, LMX through lmx_to_musicxml(strict=True), so a line whose LMX does not convert counts as a failed line (NED 1), not as a repaired one.
SMT scratch gets 3 seeds in this first round because a run costs 0.67 GPU-h on hel; the seed-0-first rule (stage2_table.md, G10) is kept for the 7B start points.

## Input audit (tmp/audit_fmt/pairs.txt, 20 random line pairs read; counts from the code that trains)
- Same 8,000 ids and images in both arms (select() on the two sources gives the same first and last id). Leak and work exclusions: the LMX source reuses those of olimpic-synthetic-norm.
- Tokens per line over the 14,390 rows: kern mean 351, max 3,572; LMX mean 274, max 962. In the 8,000 selected: 14 kern lines (0.18%) are over the 1,510-token cap and dropped from training; 0 LMX lines. Reported beside the result.
- 0 of the LMX tokens are outside vocab_lmx.json.
- Conversion floor (data/reports/format_floor.md, first 100 lines of olimpic-scanned): kern 0.0620 (99 of 100 converted), LMX 0.0266 (100 of 100). Printed beside the NED.
- Not audited: whether LMX drops information that matters at the system level beyond the ~4% of nodes the converter drops (LMX report).

## Read-out (fixed now)
Per arm mean and standard deviation over 3 seeds, shown as n=3; NED (down is better), failed lines, lines at the token cap, train tokens, GPU-h. One table, generated from manifests and score JSON by a script. Confirm tier not touched here.
- If F-lmx is below F-kern by more than the larger seed sd: LMX is the better target for SMT scratch, and the LMX rows of the table are run for the other start points.
- Otherwise: no difference at this step budget; kern stays (smaller change to everything built so far) and the floor decides.
Not in this round: arm (c) kern then LMX (needs the output layer extended; built after this result).
