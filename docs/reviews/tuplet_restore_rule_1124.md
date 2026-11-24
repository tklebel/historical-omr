TUPRULE: SMT 0.2548 -> 0.2447, 7B 0.2436 -> 0.2394 (3 starts each); tuplet-line NED SMT 0.4451 -> 0.3700, 7B 0.4408 -> 0.4077

# Tuplet restore rule (T198, 2026-11-24)

Result: the rule helps on lines whose truth has tuplets and hurts on all other lines; the headline gets worse. Do not adopt it as is.
Scored on OLiMPiC scanned tuning-dev (1,396 lines), frozen harness 47ede4e5, LMX lenient conversion, n = 3 starts per model. MEASURED unless marked.

## Numbers (mean OMR-NED over songs, as the harness reports; split = pooled sum ed / sum max(gt, pred symbols))
| model | headline s0 / s1 / s2 | mean | 287 tuplet lines (pooled) | other 1,109 lines (pooled) |
|---|---|---|---|---|
| SMT before (smt.matched.lmx.256k) | .2708 / .2518 / .2419 | .2548 | .4451 | .1858 |
| SMT rule v1 (.tupfix) | .2602 / .2486 / .2254 | .2447 | .3700 | .1988 |
| SMT rule v3, >= 3 windows (.tupfix3) | .2644 / .2436 / .2290 | .2456 | .3964 | .1905 |
| 7B before (vlm.a3.lmx.bs4) | .2338 / .2303 / .2668 | .2436 | .4408 | .1706 |
| 7B rule v1 (.tupfix) | .2304 / .2253 / .2625 | .2394 | .4077 | .1768 |
| 7B rule v3 (.tupfix3) | .2284 / .2250 / .2631 | .2388 | .4162 | .1728 |
Split means are the mean of the three per-start pooled values. "Before" split values reproduce the manager's 0.4451 / 0.4408 / 0.1858 / 0.1706. Per-start split values: see data/eval/results/<model>/olimpic-scanned.tuning[.s1|.s2].json (pages[].ed, gt_numsyms, numsyms).
Definitions used: tuplet line = truth LMX contains `tuplet:start` (287 lines; 314 lines contain any `NinM` token). True tuplet tokens 15,772 = all `NinM` tokens (11,464) + `tuplet:start`/`tuplet:stop` (4,308) over the 1,396 truth lines (tmp/band/lmx/<page>.lmx).

## What the models write (claim check, MEASURED on s0 files)
- Tuplet tokens in predictions over all 1,396 lines: SMT 6,628 / 7,654 / 6,684 (s0/s1/s2), 7B 7,748 / 7,081 / 8,245. The helper's 6,628 and 7,748 are the s0 values: CONFIRMED.
- Tuplet lines with no tuplet token in the prediction: SMT s0 152 (helper said 155), 7B s0 117 (helper said 122), of 287. Close, not identical.
- 10 examples (truth measure vs predicted measure, SMT s0): docs/reviews/tuplet_restore_examples_1124.txt. Pattern: the model writes the notes at full value, with no `3in2`, no `tuplet:start/stop`, while the `backup` tokens still carry the true bar length (e.g. o0055: voice 1 has 3 unmarked eighths, backup = half+quarter = 3/4, voice sums to 7/8).
- Other lines in the 10 examples: o0185/o0186 (6in4 groups) have a wrong backup (`backup whole backup eighth`), so the bar length itself is wrong and the rule cannot fire there.

## The rule (ops/tuplet_restore.py, own code; no homr code read or copied)
LMX writes a tuplet note as: type, `NinM`, dot, accidental, stem, staff, beam, tied, `tuplet:start|stop`, other marks (Linearizer.py:175-246, READ). Bar length: sum of the first `backup` group of the measure (backups are written by the model and are mostly right); no backup -> time signature of the line, else the commonest backup length of the line (these two fallbacks never fired: every fix used the backup source). For each voice of a bar that is longer than the bar and has no `NinM` token: look for non-overlapping windows of 3 / 6 / 5 consecutive events (chord = one event) with the same undotted type (3in2, 6in4, 5in4), the window start aligned to its true span, whose summed saving equals the excess exactly. Wrap each window as the truth does. Several solutions: fewest non-3in2 windows, then leftmost. Search budget 30,000 nodes per voice, over budget or no fit: voice unchanged. Truth check: the rule changes 6 of 1,396 truth lines (all via 2in3 windows, which the final rule does not allow; with the final rule 0 of the voices in truth are changed by 3in2/6in4/5in4: not re-run after dropping 2in3, INFERRED from the removal). 2in3 (voice too short) was tried first and dropped before scoring: it fired 946 times on s0 and mostly meant a dropped note, not a duplet. It is switchable with TUP_2IN3=1, not scored.
v3 = same rule, applies only when a voice needs >= 3 windows (TUP_MINWIN=3), tried because v1 fired mostly on non-tuplet lines.

## What the rule did (v1, per start s0/s1/s2)
- Voices changed: SMT 392 / 641 / 394, 7B 269 / 258 / 199. Of these, ambiguous (more than one fit): SMT 241 / 375 / 244, 7B 157 / 176 / 127.
- Where they were: over the 6 runs, 2,153 changed voices, 774 (36%) on the 287 tuplet lines, 1,379 (64%) on the other 1,109 lines. Voices needing >= 3 windows: 78% on tuplet lines (v3 uses this).
- Tuplet tokens (NinM + start + stop) added: SMT 4,059 / 7,082 / 4,453, 7B 2,396 / 2,995 / 2,106. Predicted total becomes SMT 10,687 / 14,736 / 11,137 and 7B 10,144 / 10,076 / 10,351 against 15,772 true.
- Tokens restored in the right place (lower bound: only bars where the measure count of the line equals truth and the note count of the bar equals truth): SMT 644 / 699 / 890, 7B 483 / 712 / 340. So at most about 16% of the added tokens are verified right; the true share is higher but unmeasured.
- Bars changed wrongly (bar equal to truth before, different after): 0 in all six runs. This is vacuous: the rule only touches bars whose notes do not add up to the backup, which are never equal to truth. The harm is on bars that were already wrong in another way, and shows in the NED of the other 1,109 lines (+0.013 SMT, +0.006 7B pooled).
- Bars made exactly equal to truth: SMT 8 / 11 / 16, 7B 7 / 15 / 9.

## Reading
- On tuplet lines the rule cuts NED by 0.075 (SMT) and 0.033 (7B). The other 1,109 lines get worse, so the headline drops 0.010 (SMT) and 0.004 (7B). v3 loses less on other lines but also gains less; headline about equal to v1 (SMT .2456, 7B .2388).
- Cause (INFERRED): about 20% of the voices with an overlong bar come from other errors (extra or wrong notes); with only the bar length as evidence the rule cannot tell them from missing triplet marks. Beam and stem tokens in the prediction (a beamed group of 3 under one beam) were not used and could separate the cases; not tried.
- Not done: no Part G verdict, no paired bootstrap, no audit by opus-auditor; numbers are unaudited.

## Files
ops/tuplet_restore.py; jobs/score_tupfix.sh, jobs/score_tupfix3.sh (+ .log); data/runs/tupfix/{matched,bs4}.s{0,1,2}/ and data/runs/tupfix3/... (manifest and decode.log copied, pred jsonl rewritten, score json); originals untouched. Results: data/eval/results/{smt.matched.lmx.256k.tupfix,vlm.a3.lmx.bs4.tupfix,smt.matched.lmx.256k.tupfix3,vlm.a3.lmx.bs4.tupfix3}/. Tuning tier is not in the sealed ledger (eval/harness.py:274, only test and confirm are), so these 12 scorings wrote no ledger rows.
