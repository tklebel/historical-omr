# Render builder timing, 2026-11-10 (ledger T50, SOTA step 2a)

What was run: `ops/render_lines.py --timing 200 --workers 4`, output `data/logs/render_timing_1110.json` (copied below by hand). 200 PDMX scores drawn at random (seed 0) from the 42,409 scores that pass the filter (one PDMX track, licence conflict False, valid, deduplicated arrangement, work key not an eval work or an OLiMPiC tuning/confirm song). Each of the 200 scores was run through BOTH renderers, so the two columns are paired. At most 8 systems per score (evenly spaced), same as the production run. Drop rule: fewer than 29 notes in the system (see below). Unaudited; one run, one sample of 200, so the numbers carry a few percent of sampling noise.

Load: artemis load average was 194 / 187 / 161 (1, 5, 15 min) on 384 cores when the run started, with 4 workers of ours. The seconds below are therefore measured on a busy machine and are likely on the high side.

Note threshold (measured, not chosen): data/datasets/rendered-32k-lmx/note_threshold.json. Notes per line counted in the 14,390 lines of data/datasets/olimpic-synthetic-lmx/train.jsonl (pitch tokens of the ekern; each chord note counts, rests do not): 1st / 5th / 10th percentile / median = 20 / 29 / 35 / 56. Rule: drop a system with fewer than 29 notes; that is 4.58% of the OLiMPiC training lines.

| | MuseScore 3.6.2 | Verovio |
|---|---|---|
| scores with a system layout | 200 of 200 | 198 of 200 (2 measure-count mismatch) |
| systems per laid-out score (mean) | 6.60 (1,319 systems) | 6.03 (1,193 systems) |
| systems processed (cap 8 per score) | 972 | 883 |
| dropped: fewer than 29 notes | 411 (42%) | 323 (37%) |
| dropped: other (kern conversion crash or spine mismatch, LMX token outside the vocabulary, too wide, token outside the kern vocabulary) | 43 (4.4%) | 61 (6.9%) |
| kept lines | 518 (2.59 per score) | 499 (2.50 per score) |
| seconds per score | 1.80 | 0.43 |
| seconds per system processed | 0.370 | 0.098 |
| seconds per kept line | 0.695 | 0.174 |
| of which layout / labels / images (s over 200 scores) | 292 / 14 / 51 | 18 / 12 / 55 |
| layout failures per score (MuseScore: 1 staff lines not whole staves, 1 ambiguous system gaps) | 2 of 200 (1%) | 2 of 200 (1%) |

MuseScore time is almost all the application start and page layout (292 of 360 s). Kern conversion crashes of musicxml2hum (signal 6 or 11, shimmed to a plain exit) were 5 systems of MuseScore and 11 of Verovio.

CPU estimate (mean of the two renderers, 0.435 s per kept line, one CPU, busy machine): 128,000 lines = 15.5 CPU-hours (about 2 h wall at 8 workers); 512,000 lines = 62 CPU-hours (about 8 h wall at 8 workers). Add about 1 minute per 1,500 scores for extracting members from mxl.tar.gz. 32,000 lines = 3.9 CPU-hours.

What does not fit: at 2.5 kept lines per score the 42,409 one-track scores give about 106,000 lines before the OLiMPiC-overlap and line leak checks. 128,000 lines needs about 51,000 scores, so it already exceeds the pool; 512,000 needs 205,000. To reach those sizes the filter must open to scores with 2 to 4 PDMX tracks (10,958 / 3,936 / 7,655 deduplicated scores; their lines have no LMX when they have more than one part, so they would count only for kern targets), drop the deduplication (182,845 valid one-track scores instead of 42,409), or raise the 8-systems-per-score cap. That decision is not taken here.

LMX limits found: only one part with up to 3 staves has LMX (the vocabulary has no staff:4 and no part marker); clef tokens such as PERCUSSION2 or TAB5 and time signatures with more than 16 beats are outside vocab_lmx.json and those systems are dropped and counted.

## Cap for the 128k build (ledger T63, D-2026-11-10-e), written 2026-11-10

Source: the journal of the 32k build (data/datasets/rendered-32k-lmx/journal.jsonl): 12,283 of the 42,409 selected scores (29%, taken in the seeded order), each with its number of laid-out systems n and the lines kept at cap 8. Unaudited estimate; the build itself verifies it.

Systems per score (n), 12,283 scores: 0 systems 56; 1-4: 6,538; 5-8: 3,428; 9-12: 848; 13-16: 420; 17-24: 496; 25-32: 219; 33-64: 207; 65 or more: 71. Mean 7.26.
Kept lines per score at cap 8 (observed): 0 lines 2,697 scores; 1: 1,559; 2: 2,462; 3: 2,101; 4: 1,227; 5: 633; 6: 454; 7: 502; 8: 648.
Kept share of processed systems rises with score length (kept lines / systems processed): scores with 1-8 systems 0.534 (21,440 / 40,143), 9-16: 0.602, 17-32: 0.663, 33 or more: 0.662. A flat 0.562 would underestimate the gain from a higher cap, so the table uses the per-bin share.

Estimate for all 42,409 scores, usable = 85% of kept lines (the cap-8 32k set had 14.6% excluded):

| cap | kept lines | usable at 85% | scores with more than cap systems (of 42,409) |
|---|---|---|---|
| 8 | 114,043 | 96,936 | 7,806 |
| 12 | 130,435 | 110,870 | 4,879 |
| 16 | 141,556 | 120,323 | 3,428 |
| 20 | 149,459 | 127,040 | 2,365 |
| 22 | 152,479 | 129,607 | 2,034 |
| 24 | 155,054 | 131,796 | 1,716 |
| 26 | 157,236 | 133,651 | 1,440 |

Smallest cap with an estimated 128,000 usable lines: 22 (129.6k, 1.3% margin; cap 20 gives 127.0k, short). Chosen: cap 22, systems taken per score = the 22 with the smallest md5(score id + index) (nested: a larger cap only adds systems). If the verified usable count is below 128,000 the cap is raised in steps of 2 and only scores with more than the old cap systems are re-rendered; the final cap is reported.

Reuse: scores with at most 8 systems were rendered in full at cap 8, so their journal entries and images are identical at any cap and are copied from the 32k set (read only) into the 128k set (ops/render_lines.py --reuse-from). Scores with more than 8 systems were rendered with 8 evenly spaced systems, not the nested choice, so they are rendered again.

## Result of the cap-22 build (2026-11-10, run by the project session from data/datasets/rendered-128k-lmx; unaudited)

All 42,409 selected scores processed (cap 22, nested). 145,433 lines kept (musescore 72,109, verovio 73,324), 255,041 of 317,756 systems candidates. After the leak chain (v1, v2, v1b, v1c; v1c ran without the score-level option here): 25,672 lines excluded (v1c alone: 3,915 matches, 10,595 unjudgeable), 119,761 usable. The required 128,000 is NOT reached: short by 8,239 (6.4%). The estimate above gave 129.6k because it assumed 15% exclusion; the measured exclusion is 17.7%. subsets/32k_ids.txt written (32,000 ids, seed 0, stratified renderer x staves: 7,576 / 8,532 / 6,498 / 9,394). To reach 128k from this pool the cap would have to rise well beyond 26 (estimate table: +1.9k per 2 systems of cap), so the dedup pool of 42,409 scores probably cannot give 128k; the no-dedup series (T66) is the other route. Decision for the Manager.

## Final 128k set: cap 36 (2026-11-10, run by the render worker and the project session; unaudited)

One nested render at cap 40 (cap-22 set reused), same leak chain (v1, v2, v1b, v1c; v1c with score_level false, trigger null, run 16, min_distinct 4). Usable lines per nested cap, from `ops/render_lines.py --usable-table` (cap 22 reproduces the earlier 119,761):
22: 119,761; 24: 121,682; 26: 123,274; 28: 124,694; 30: 125,877; 32: 126,896; 34: 127,788; 36: 128,582; 38: 129,248; 40: 129,884.
Smallest even cap with >= 128,000: 36 (cap 34 is 212 lines short). Final set at the time of the count: 128,582 usable lines from 31,284 of the 42,409 scores (superseded 2026-11-11: after two copy scores were excluded the set has 128,571 usable lines from 31,282 scores) (train.jsonl restricted to cap 36; wider files kept as *.capwide_full.*, cap-22 as *.cap22.*). subsets/32k_ids.txt redrawn from this set (32,000 ids, seed 0; strata musescore 1-staff 7,290 / 2-staff 8,757, verovio 6,226 / 9,727).
Usable lines per score (10 = 10 or more): 1: 7,051 scores; 2: 8,852; 3: 6,030; 4: 2,628; 5: 1,290; 6: 907; 7: 644; 8: 488; 9: 436; 10+: 2,958.
Concentration (usable lines of the final set by systems per score, systems_total from the journal): scores with more than 22 systems: 2,038 scores, 1,585 with usable lines, 30,590 lines = 23.8%; more than 36 systems: 807 scores, 12,756 lines = 9.9%; 65 or more systems: 308 scores (the 71 earlier was a count in the 12,283-score sample of the 32k journal), 207 with usable lines, 4,733 lines = 3.7%.
The 32k build (rendered-32k-lmx, cap 8) was built before v1c existed and has no v1c file; the 32k ids of the 128k set are drawn from the v1c-checked final set.

## Result of the 128k build, 2026-11-10 (ledger T63; numbers pasted from tool output, unaudited)

First attempt, cap 22: 145,433 lines, 25,672 excluded by the leak chain (17.65%), 119,761 usable, short of 128,000. The estimate above (129.6k) was wrong on two counts: it assumed every one of min(n, cap) systems becomes a candidate (the build had 255,041 candidates, 3.6% below that), and it assumed 15% exclusion. Manager ruling: one nested render at cap 40 (157,882 lines, journal and images of the cap-22 run reused, only scores with more than 22 systems got new systems), then the smallest even cap whose usable count is at least 128,000.

Usable lines per even cap (`ops/render_lines.py --usable-table`; lines of the cap-40 set whose system index is in pick_systems at that cap, minus every id in leak_check.json after v1, v2, v1b, v1c):

| cap | 22 | 24 | 26 | 28 | 30 | 32 | 34 | 36 | 38 | 40 |
|---|---|---|---|---|---|---|---|---|---|---|
| usable | 119,761 | 121,682 | 123,274 | 124,694 | 125,877 | 126,896 | 127,788 | 128,582 | 129,248 | 129,884 |

Check of the method: the cap-22 row (119,761) equals the usable count of the separate cap-22 build, and all 157,882 lines of the cap-40 set lie inside pick_systems at cap 40.

Final cap 36 (128,582 usable at the count; 128,571 after the 2026-11-11 exclusion of two copy scores). The set was cut to cap 36 in place (`--restrict-cap 36`): train.jsonl 156,290 lines (musescore 77,284, verovio 79,006), leak_check.json cut to those ids (27,708 excluded), 427 ekern-only rows. The cap-40 files are kept as *.capwide_full.*; the cap-22 files as *.cap22.*.

v1c matters for the cap: v1c added 4,360 exclusions at the cap-40 set (v1 + v2 + v1b alone exclude 23,638, with v1c 27,998; corrected 2026-11-11 after the cold read, the earlier figures used the stale cap-22 leak_check.v1_only.json). Without v1c the usable counts would be 123,766 / 125,744 / 127,395 / 128,867 at caps 22 / 24 / 26 / 28 (cap 28 would be the smallest even cap). The chain includes v1c, so the table and cap 36 use it. The 32k build (rendered-32k-lmx) has no v1c file and no v1c entry; it was built before that step existed, so its 27,255 usable is not under the same rule. v1c settings in the cap-22 and cap-40 chains are equal: score_level false, trigger null, run 16, min_distinct 4, eval_answers 3,620.

Final set (cap 36): scores selected and processed 42,409; scores with at least one line 32,993 (9,416 have none: every system under 29 notes or failed). Systems laid out 317,756; candidates at cap 40 274,032; dropped below the 29-note threshold 95,655 (cap-40 build, all processed systems). Excluded by the chain, by source of the match (ids in leak_check.json, final set): too short to judge ("n") 11,415; olimpic-scanned-calib 3,245; openscore-quartets-camera 5,756; musicorpus-test 2,682; musicorpus-calib 1,373; polish-scores 496; openscore-lieder-camera 211; collabscore 8; hash matches 2,522. Usable 128,582 (musescore 64,479, verovio 64,103). Images of the final set 4.56 GB (images/ also holds the systems cut away by the restriction: 4.7 GB on disk in all).

Lines per score, final set (scores: lines): 0: 9,416; 1: 5,092; 2: 8,317; 3: 7,263; 4: 4,011; 5: 1,874; 6: 1,068; 7: 737; 8: 569; 9: 417; 10: 367; 11-19: 2,362; 20 or more: 1,326. Usable lines per score: 0: 11,125; 1: 7,051; 2: 8,852; 3: 6,030; 4: 2,628; 5: 1,290; 6: 907; 7: 644; 8: 488; 9: 436; 10: 368; 20 or more: 910.
Scores with more than 22 systems: 2,038 of 42,409; their share of the final lines 37,441 of 156,290 (23.96%), of the usable lines 30,590 of 128,582 (23.79%). Scores with 65 or more systems: 308 (the 71 quoted earlier came from the 12,283-score sample of the 32k journal); share of final lines 5,639 (3.61%), of usable 4,733 (3.68%).

32k point: `data/datasets/rendered-128k-lmx/subsets/32k_ids.txt`, 32,000 ids, seed 0, drawn from the 128,582 usable lines stratified by renderer x one/two staves (musescore 1-staff 7,290 of 29,292 usable, 2-staff 8,757 of 35,187; verovio 1-staff 6,226 of 25,016, 2-staff 9,727 of 39,087). Checked on the real file: 32,000 distinct ids, all usable. Determinism, size, usable-only and proportionality are in tests/test_render_lines.py. This set is not the cap-8 32k set.
