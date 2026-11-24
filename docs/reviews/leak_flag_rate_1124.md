# T176: why 26 of 298 machine-transcribed lines are flagged by the leak check (8.7%) when D 2026-10-13 measured 0.7% wrong flags

Date (date -u): Tue Nov 24 11:00 UTC 2026. Repo HEAD 005ce584. No threshold or code changed. Scripts: ops/t176_flags_machine.py (items 1 and 2), ops/t176_flags_controls.py (item 3), ops/t176_flags_calib_full.py (item 3 on the full 10-13 set and the gram look). Run under systemd-run MemoryMax=24G, .venv.

## Answer in short
The gap comes mainly from the set of eval answers, not from the machine lines. data/firewall/eval_grams.json now holds 3,472 answers; 2,529 of them (73%) are OLiMPiC scanned calibration systems added on 2026-10-16, after the 0.25 calibration of 10-13. The 10-13 run compared against 737 page-level eval answers only (calibrate_sym.py builds with kinds=("eval",)). Each OLiMPiC answer is one printed system with a median of 28 distinct interval 6-grams (page answers: far more). Containment is divided by the smaller set, so an answer with 20 to 25 grams is "contained" at 0.25 after only 5 or 6 shared 6-grams, and those shared grams are mostly generic (runs of repeated pitch, +3 -3 alternations). The same effect shows on real OMR output of historical pages, which has nothing to do with our model: the 10-13 calibration predictions, scored again against today's file, flag 326 of 1,703 (19.1%) against 8 of 1,703 (0.47%) against the four eval sets. So the 0.7% figure no longer describes this file. Line length matters through the same min() rule. Repetitive machine output is a small part, not the cause.

## 1. The 26 flags reproduced
Lines in data/tmp-pl-sample/work/lines.jsonl with stage leak or accepted: 298. Grams recomputed from work/xml/<id>.musicxml with firewall.keys.interval_ngrams (n = 6), compared with all 3,472 answers with firewall.keys.containment, flag at >= 0.25: 26 flagged, 272 not. Same as summary.json (26 leak, 272 accepted). Matching answer of the 26: 16 are OLiMPiC calibration systems, 6 openscore-quartets-camera, 2 musicorpus-test, 1 polish-scores, 1 musicorpus-calib.

## 2. The 26 flagged lines
"Top-3 share" = share of the line's 6-gram occurrences (with repeats, counted from the musicxml) that belong to its 3 most common 6-grams; above 0.30 I call the line a loop. "Shared" = number of distinct 6-grams the line and the answer have in common.

| line | library | containment | matched eval answer | distinct 6-grams in line | shared | distinct 6-grams in answer | line top-3 share | line repeats |
|---|---|---|---|---|---|---|---|---|
| 19208807dcd4 | internet_archive | 0.450 | olimpic-scanned-calib/o0639 | 64 | 9 | 20 | 0.22 | no |
| 19208807dcd4 | internet_archive | 0.400 | olimpic-scanned-calib/o0142 | 101 | 8 | 20 | 0.07 | no |
| 18a12d1c9570 | bsb_mdz | 0.400 | olimpic-scanned-calib/o0560 | 55 | 8 | 20 | 0.20 | no |
| 941de173c6b0 | bsb_mdz | 0.400 | olimpic-scanned-calib/o0134 | 50 | 8 | 20 | 0.13 | no |
| 1049c3ce12e6 | bsb_mdz | 0.381 | openscore-quartets-camera/p059 | 21 | 8 | 303 | 0.25 | no |
| 1049c3ce12e6 | bsb_mdz | 0.375 | musicorpus-test/p177 | 24 | 9 | 154 | 0.46 | yes |
| 941de173c6b0 | bsb_mdz | 0.350 | olimpic-scanned-calib/o0142 | 74 | 7 | 20 | 0.07 | no |
| e687d4eec165 | bsb_mdz | 0.348 | polish-scores/p019 | 23 | 8 | 133 | 0.28 | no |
| 63e92989fdf2 | internet_archive | 0.333 | openscore-quartets-camera/p076 | 21 | 7 | 385 | 0.18 | no |
| 47398d936c1f | internet_archive | 0.304 | olimpic-scanned-calib/o1702 | 70 | 7 | 23 | 0.19 | no |
| 907c6b1b16d3 | internet_archive | 0.304 | olimpic-scanned-calib/o1135 | 50 | 7 | 23 | 0.11 | no |
| 717387abdd1f | bsb_mdz | 0.286 | olimpic-scanned-calib/o1526 | 47 | 6 | 21 | 0.14 | no |
| d3bb93058c5b | bsb_mdz | 0.280 | olimpic-scanned-calib/o0637 | 51 | 7 | 25 | 0.31 | yes |
| 28a13137d422 | bsb_mdz | 0.273 | olimpic-scanned-calib/o0437 | 65 | 6 | 22 | 0.05 | no |
| aee487d92c75 | bsb_mdz | 0.267 | openscore-quartets-camera/p150 | 30 | 8 | 248 | 0.16 | no |
| 18a12d1c9570 | bsb_mdz | 0.267 | openscore-quartets-camera/p240 | 45 | 12 | 296 | 0.19 | no |
| 6a395b177aa3 | bsb_mdz | 0.261 | olimpic-scanned-calib/o0145 | 122 | 6 | 23 | 0.22 | no |
| 153efb9413b3 | internet_archive | 0.258 | musicorpus-calib/c036 | 69 | 8 | 31 | 0.16 | no |
| b65049b90b05 | bsb_mdz | 0.250 | olimpic-scanned-calib/o0142 | 107 | 5 | 20 | 0.10 | no |
| 56f453dee965 | internet_archive | 0.250 | openscore-quartets-camera/p091 | 24 | 6 | 302 | 0.12 | no |
| 499b52e09c07 | internet_archive | 0.250 | musicorpus-test/p262 | 32 | 8 | 138 | 0.15 | no |
| c099889fbc6f | bsb_mdz | 0.250 | openscore-quartets-camera/p210 | 32 | 8 | 284 | 0.15 | no |
| 138b226ec850 | bsb_mdz | 0.250 | olimpic-scanned-calib/o0142 | 44 | 5 | 20 | 0.18 | no |
| aee487d92c75 | bsb_mdz | 0.250 | olimpic-scanned-calib/o0452 | 51 | 6 | 24 | 0.06 | no |
| 1fe48101673a | internet_archive | 0.250 | olimpic-scanned-calib/o0134 | 81 | 5 | 20 | 0.12 | no |
| 3b9e496802ec | internet_archive | 0.250 | olimpic-scanned-calib/o0142 | 45 | 5 | 20 | 0.50 | yes |

What the table says:
- Shared grams: 5 to 12 per flag (median 7). The best containment is only 0.25 to 0.45. No flag is a near copy.
- The smaller set is the answer in 16 cases (answers of 20 to 31 grams) and the line in 10 cases (lines of 21 to 32 grams against page answers of 133 to 385 grams): all 26 flags rest on a small denominator.
- Loops: 3 of the 26 flagged lines have top-3 share above 0.30 (0.31, 0.46, 0.50); median top-3 share 0.157 flagged against 0.098 for the 272 not flagged. Over 0.30: 3 of 26 flagged, 7 of 272 not flagged. A small tilt, not an explanation. Repeated-pitch and alternation grams do appear among the shared ones (the most widely shared gram of the intersection is a run of zeros in 12 of the 26 flags and a +n -n alternation in 10), which is the part of the loop idea that holds: generic grams, present in real music too. These grams occur in a median of 36 of the 3,472 answers each, while 76% of all grams of 80 machine lines occur in no answer at all.
- The matched answers are not repetitive: the OLiMPiC ones are 20 to 25 grams long (short, one system), top-3 share not computed for them (the cache stores sets, not counts); I did not compute it, so "the answer is repetitive" is not tested.
- Flags by line length (distinct grams): 20-29: 5 of 64; 30-49: 7 of 105; 50-99: 11 of 121; 100 and more: 3 of 8. Rate does not fall with length, so line length alone is not the driver.
- Flags if the 2,529 OLiMPiC entries are left out of the comparison: 11 of 298 (3.7%), and 9 of 298 (3.0%) also without the 206 musicorpus-calib entries. With only the four eval sets, 9 of 298 (3.0%). The remaining 3% is still above 0.47%, see 4.

## 3. Controls (flag at 0.25, containment against eval_grams.json)
Control A, clean OLiMPiC tuning-dev ground truth (data/eval/olimpic-scanned/manifest.jsonl, tier tuning: 1,396 lines, all are in eval_grams as olimpic-scanned-calib/oNNNN; 675 of them have 20 or more grams, median 28 grams, the others are too short to check). Random.Random(0) sample of 298 of the 675, each against all 3,472 entries except its own:
- 162 of 298 flagged (54.4%). On all 675: 362 (53.6%).
- Same, also leaving out the other systems of the same song (allman song id): 56 of 298 (18.8%); all 675: 119 (17.6%). The rest is neighbouring systems of one song sharing phrases (OLiMPiC systems are consecutive pieces of the same song), which a pool page of a different work would not have.
- Against the 943 non-OLiMPiC entries only: 35 of 298 (11.7%); all 675: 76 (11.3%).
This is the 10-13 setting (clean text against everything else), with the 10-16 entries included. Not comparable with the machine lines in kind, but it shows that a clean, correct 28-gram OLiMPiC line is flagged against this file in more than half of the cases, and in 19% even when its own song is removed.

Control B, real OMR output as in the 10-13 calibration (data/firewall/sym_calibration.json, ops/calibrate_sym.py: copista-28m, copista-2m, Audiveris transcriptions of eval pages; 1,703 measurable). Each prediction against answers of a different eval set, as in 10-13:
- Stored 10-13 result: 8 of 1,703 (0.47%) predictions with neg_max >= 0.25. The decision text gives 0.7% of pages, taken as any tool per page.
- Recomputed today against the four eval sets of 10-13 (my parse, current eval_grams): 8 of 1,703. The 10-13 number is reproduced.
- Recomputed against all current entries (OLiMPiC and musicorpus-calib included): 326 of 1,703 (19.1%).
- Random.Random(0) sample of 298 of the 1,703: 54 flagged (18.1%) against all current entries, and the same 54 are flagged by the OLiMPiC entries alone; 10 (3.4%) against the non-OLiMPiC entries only. Median grams of those predictions 188.5 against 44 for the machine lines.

Control B shows the effect is in the answer set: real OMR output of real pages, unrelated to our transcriber, goes from 0.47% to 19.1%. The machine lines (8.7%) are below the 19.1% of the real OMR output. Why is not established: the machine lines are shorter (which should push the rate up), the page-level OMR output has more chances to hit one of 2,529 entries; both are guesses. The two groups differ in too many ways to compare closely.

## 4. Which explanation
- A different eval_grams set: yes, the main cause, measured. Same predictions, same threshold, 8 of 1,703 against the four sets of 10-13 and 326 of 1,703 against today's file; 3.0% to 3.7% of machine lines are flagged without the OLiMPiC entries against 8.7% with them.
- Different line length distribution: a part of it through the min() rule, because both sides are short (the OLiMPiC answer has 20 to 31 grams; 5 shared grams reach 0.25). It is not tested apart from the answer set: line length alone gives no trend (item 2), and the machine lines (median 44 grams) are shorter than the 10-13 predictions (median 197), which fits the 3.0% against the 0.47% remaining with the four eval sets, but I did not isolate it (guess).
- Repetitive machine output: minor. 3 of 26 flagged lines are loops, the shared grams are generic zero-run and alternation grams, but unflagged lines are not clearly different. Not the cause.
- Something else: the 16 of 26 matched answers being OLiMPiC systems of the same kind of piano music as the transcriber's training data (OLiMPiC synthetic lines) could make the model write OLiMPiC-like patterns. I did not test this (the control for it would be a different transcriber, which does not exist here); it would add to the OLiMPiC matches. Guess.

## Not established
- Whether any of the 26 flags is a true leak (the same music as an eval work). I read grams, not images or titles. Shared grams of 5 to 12 with containment up to 0.50 are not a proof either way. The 0.25 threshold was chosen for page answers and has no measurement for 20-gram answers.
- Why 3.0% remain against the four eval sets (9 of 298) when the 10-13 rate is 0.47%: line length, the different transcriber, and the sample (298) are all possible; not separated.
- Whether the 10-13 calibration set included musicorpus-calib or OLiMPiC entries: no (calibrate_sym.py uses kinds=("eval",)), read from the code, and the recompute against the four sets gives the stored 8 of 1,703.
- The top-3 share of the matched answers (the cache holds sets, no counts).
- Control A includes same-song neighbours unless removed; I report both.

## Not changed
No threshold, no code in train/ or firewall/, no eval_grams.json. Whether the OLiMPiC entries should count in the leak check for pseudo-labels, or need their own rule (say a larger minimum number of grams in the answer), is a decision for the Manager; I have not made it. This also affects the 26 rejections of T163: with the OLiMPiC entries out, the accepted count would rise by 15 or fewer lines (11 of 298 would stay flagged).

FLAG: 26 of 298 machine lines; 162 of 298 clean OLiMPiC lines
VERDICT: DRAFT
