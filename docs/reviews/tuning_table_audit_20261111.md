*Names a run erased under protocol 14 on 2026-11-29 (see DECISIONS D-2026-11-29-p); dated record, not current state.*

# Tuning-dev table audit, re-check of 2026-11-28 (T2)

Source of the re-check: the Manager's cold audit reviews/historical-omr-damage-numbers-audit-20261128.md (QUALIFIED, audited on sonnet) and the earlier table audit reviews/historical-omr-t2-tuning-tables-audit-20261128.md. All numbers are re-read from data/eval/tuning_ledger.jsonl (91 lines; 1,396 is the number of scored lines, n_pages, not the ledger length), scoring-code hash 47ede4e5f495926e, OLiMPiC scanned tuning-dev, OMR-NED, lower is better.

VERDICT: QUALIFIED. Recomputed from the ledger rows: damage (beat1.agepaper, lines 83, 88, 89) 0.2249 / 0.2405 / 0.2379, mean 0.2344, SD 0.0083, n=3; control on the current decoder path (smt.matched.lmx.256k.redecode, lines 85-87) 0.2617 / 0.2523 / 0.2559, mean 0.2566, SD 0.0047, n=3; difference 0.0222; Welch t = -4.01, p = 0.025 (df 3.2; recomputed here with scipy: t = -4.001, p = 0.0253); exact permutation p = 0.10 two-sided (2 of 20 splits, recomputed here), 0.05 one-sided, the smallest possible with 3 against 3 (every damage start is below every control start). Same-start noise (retrained rerun smt.matched.lmx.256k.rerun 0.2575 against 0.2617 current path / 0.2708 old path for the original run): retraining 0.0042, decode path 0.0091 at start 0: both far below the 0.0222 gap. With the rerun as a fourth control point p = 0.029 (optimistic: the rerun repeats start 0). Statement supported: on tuning-dev, the small SMT LMX model trained 256,000 steps with olimpic damage scores lower (better) OMR-NED than the matched control, by 0.022 (n=3 against 3). Not supported: any claim over homr 0.7.1 (0.2016), any claim about the 7B model or about height, any figure on the dev or test split.

## Corrections of earlier wording (this session's own text)
- Per-start shift of the decoder path, current minus old: start 0 -0.0091 (the current path scored lower there), start 1 +0.0004, start 2 +0.0141; mean +0.0018. "About 0.003" is not constant.
- Damage start 0 has no 'damage check: 32 of 32' line in its train.log (starts 1 and 2 do) and its decode commit is not recorded: its decoder path is inferred current (decoded 2026-11-25, after the 11-18 fp32 KV switch).
- The T186 read rule (D-2026-11-27-c, committed 12:20:05Z) was written 87 s after damage start 0 was scored (12:18:33Z, 'hint only'): the rule was fixed after seeing start 0 and before starts 1 and 2.
- The threshold 0.2548 is the old-path control mean (worst old start 0.2708). All three damage starts are also under the lowest current-path control start, 0.2523.
- Sensitivity: start 0 adjusted by +0.0018 gives a mean of 0.2350, by +0.0140 gives 0.2391; the verdict does not change.
- S4 (beat1.vlm512, line 90, 0.2177): a height test (512 against 256), not a damage test; decoded at batch 4 until an out-of-memory stop, then batch 1 (resume 228988); the controls were at height 256 and batch 4. Label: n=1, mixed-batch decode, supports nothing.

## What may go on the hackathon page
The damage line with "n=3 against 3, tuning-dev, small model, p = 0.025 Welch, 0.10 permutation" and the caveats above. No comparison with homr.
