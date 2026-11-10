# v1c score-level mode, work-level test, per-rule cost, histogram null, the 588 synthetic matches (T69 round 2, 2026-11-10)

Worker report, unaudited. Everything ran on scratch copies (`data/datasets/scratch-v1c-*`); no real training set was touched, nothing committed.
Code: `ops/leak_check_lines_v1c.py` (new flags `--score-level`, `--detail`; default behaviour unchanged), tests `tests/test_leak_v1c.py` (10 pass, 2 expected-fail that document the 13 fragment pages),
evidence script `ops/arrangement_probe/v1c_match_evidence.py`.

## 1. Score-level mode

Rule, as ruled: a pool score with at least one line matched to an eval answer (run rule, views or histogram rule; NOT "unjudgeable") is dropped whole. An unjudgeable line is kept when its score has judged lines and none matched,
dropped when the score has no judged line. A line that v1, v2 or v1b already excluded for a match (leak_check.json) counts as matched. The grouping uses the row field `score` (rendered-32k-lmx: a MuseScore hash, 9,491 scores;
olimpic-synthetic-lmx: the OLiMPiC sample number, 1,093 scores; controls: set to the eval work, see 2). Tests written first, shown RED (AttributeError, 4 failed) then green: fragment line whose score has another matched line is dropped;
unjudgeable line in a matched score is dropped; unjudgeable line in a clean score with judged lines is kept; a score with no judged line is dropped whole; matches of earlier steps count.

## 2. Work-level test on the planted controls

Method: the 2,422 unchanged eval answers (olimpic-scanned eval pages, `data/eval/olimpic-scanned/manifest.jsonl` field `song`) were grouped by work, `score` = song, v1c `--score-level --detail` run on the copy.
Output of the run (verbatim):
```
{"n_lines": 2422, "n_judged": 1608, "score_level": true, "n_unjudgeable": 814, "n_unparsable": 0, "n_matched_lines": 1588, "n_matched_first_rule": {"run": 1339, "views": 235, "hist": 14}, "n_excluded": 2422, "n_excluded_by_reason": {"score_matched": 102, "match": 2320}, "run": 16, "min_distinct": 4, "eval_answers": 3620}
kept 0
```
Lines kept: 0 of 2,422.

works with at least one matched page: 180 of 180

How this number is made: a page counts as matched when v1c matched it (run, views or histogram) or when v1, v2 or v1b matched it earlier in the chain (the chain gate is the whole chain; v1c alone matches 173 of 180 works).
works matched by v1c alone: 173 of 180. The 7 other works (5077675, 6753337, 6210961, 6379750, 6573701, 6986065, 6725890) have every page unjudgeable for v1c (all lines have no 16-run with 4 distinct values) and are matched by v1/v2/v1b on 4 to 13 of their pages.

The 13 line-level leftovers (pages that no rule matches, in the chain with v1c) and their works:

| page | work | pages in work | other pages of the work matched by v1c | why the page itself is not matched |
|---|---|---|---|---|
| o0226 | 5058194 | 12 | 10 | kern line has 31 notes, answer 39; longest shared run 7; pitch overlap 0.79 |
| o0316 | 6415075 | 15 | 9 | 27 notes vs 33; run 10; overlap 0.82 |
| o1327 | 6641170 | 12 | 11 | 26 vs 41; run 12; overlap 0.63 |
| o1431 | 4945954 | 11 | 8 | 84 vs 101; run 8; overlap 0.83 |
| o1838 | 6548435 | 14 | 9 | 31 vs 76; run 4; overlap 0.41 |
| o1962 | 6570092 | 8 | 6 | 30 vs 54; run 5; overlap 0.56 |
| o1968 | 6570092 | 8 | 6 | 27 vs 46; run 4; overlap 0.59 |
| o1999 | 6570310 | 14 | 13 | 45 vs 88; run 6; overlap 0.51 |
| o2049 | 6243836 | 27 | 10 | 18 vs 26; run 15; overlap 0.69 |
| o2054 | 6243836 | 27 | 10 | 18 vs 26; run 14; overlap 0.69 |
| o2269 | 6115317 | 15 | 13 | 66 vs 118; run 7; overlap 0.56 |
| o2335 | 6209605 | 8 | 1 | 25 vs 43; run 12; overlap 0.58 |
| o2410 | 5026306 | 20 | 15 | 41 vs 50; run 11; overlap 0.82 |

All 13 belong to a work in which another page is matched, so under the score-level rule all 13 are caught through a sibling page (verified: run above kept 0). o2335 (work 6209605) hangs on one matched sibling page out of 8.
(Notes: "run" = longest shared interval run over all views against the page's own answer; "overlap" = pitch-histogram overlap with the page's own answer, threshold 0.85. The line is a fragment of the page: fewer notes than the answer.)

leftover pages: o0226, o0316, o1327, o1431, o1838, o1962, o1968, o1999, o2049, o2054, o2269, o2335, o2410 (13 of 2,422; reason: the kern line has fewer notes than its answer page and no view shares a 16-interval run; none left after score-level exclusion)

## 3. Cost under the score-level rule (scratch copies, `--score-level --detail --merge`)

Matches per rule are first-match counts in the order run, views, histogram (a line can fire several; "fired" below counts every line where the rule fired). Verbatim run output:
```
olimpic-synthetic-lmx: {"n_lines": 14390, "n_judged": 10830, "n_unjudgeable": 3560, "n_matched_lines": 588, "n_matched_first_rule": {"run": 174, "views": 414, "hist": 0}, "n_excluded": 3815, "n_excluded_by_reason": {"score_matched": 2971, "match": 588, "score_unjudgeable": 256}}
rendered-32k-lmx:      {"n_lines": 32000, "n_judged": 29726, "n_unjudgeable": 2274, "n_matched_lines": 1012, "n_matched_first_rule": {"run": 137, "views": 871, "hist": 4}, "n_excluded": 9590, "n_excluded_by_reason": {"score_unjudgeable": 298, "score_matched": 5866, "match": 3426}}
```
("match" 3,426 on rendered-32k includes 2,397 lines that v1/v2/v1b had already excluded for a match, counted as matched by the score-level rule.)

| set (lines) | matched, first rule: run / views / histogram | rule fired on a line (may overlap): run / views / histogram | unjudgeable lines | line level: lines excluded by v1c | score level: lines excluded by v1c | excluded in total after merge |
|---|---|---|---|---|---|---|
| olimpic-synthetic-lmx (14,390) | 174 / 414 / 0 (588) | 174 / 580 / 2 | 3,560 | 4,148 (3,560 unjudgeable + 588 match) | 3,815 (588 match + 2,971 same-score + 256 score without a judged line) | 3,815 (26.5%); no earlier exclusion file |
| rendered-32k-lmx (32,000) | 137 / 871 / 4 (1,012) | 137 / 1,005 / 4 | 2,274 | +936 added to the 4,745 already excluded (5,681 in total) | +6,006 added to the 4,745 (10,751 in total, 33.6%) | 10,751 |

Reading: on rendered-32k-lmx the score-level rule removes 5,070 more lines than the line-level rule (6,006 against 936). Unjudgeable lines are no longer dropped one by one: in the synthetic set 3,560 become 256 dropped by this reason plus whatever sits in matched scores.
On the synthetic set, 235 of 1,093 scores contain a matched line, and those 235 scores hold 3,559 lines. Section 5 shows that 549 of the 588 matched lines are common accompaniment figures; only 6 scores (105 lines) contain a match I read as same piece or same tune other edition.
So the score-level rule as ruled removes about 3,450 lines of the synthetic set because of formula matches. A variant that triggers only on non-formula matches (repeat share under 0.4) is cheap to add; I did not build it.

## 4. Histogram rule null

Each of 46,390 training lines (all of olimpic-synthetic-lmx, 14,390, and rendered-32k-lmx, 32,000) against its best of 3,620 answers (note counts within 0.6 of each other, at least 20 notes). rendered-128k-lmx does not exist yet (checked; not used).
```
olimpic-synthetic-lmx lines 14390 max overlap 0.88 p99.9 0.806 p99 0.765 hist flagged 2
rendered-32k-lmx lines 32000 max overlap 0.9 p99.9 0.812 p99 0.767 hist flagged 6
ALL lines 46390 max 0.9 p99.9 0.81
```
null flagged by histogram rule: 8 of 46390

Max overlap 0.90, 99.9th percentile 0.81. The earlier figure (max 0.81 on 800 lines) was too small a sample: 8 lines are above the 0.85 threshold, 0.017%. These lines are not necessarily unrelated: 2 of them also fire the run or views rule, and I did not read the other 6.

## 5. The 588 olimpic-synthetic matches

Sample: `random.Random(1110).sample(sorted matched ids, 60)` (seed 1110). For every matched line the evidence was computed against the answer it matched: longest common run of intervals (any view of the line against the part lines and merged line of the answer),
share of positions repeating with a period of 1 to 12 intervals ("repeat share"), distinct interval values in the run, pitch offset between line and answer at the run, note counts.
Verdict rule (stated before reading the table): repeat share >= 0.4 = common formula (an accompaniment figure repeats); otherwise a run of >= 28 intervals at pitch offset 0 = same piece; otherwise a run of >= 16 intervals with >= 8 distinct values = same tune other edition (transposed or edited); else common formula.
This is a rule applied to numbers, not a musicological reading. I read the shared stretches of the five non-formula rows and of the borderline rows 0, 15, 44, 53, 54 (printed run) and kept the rule's verdict on all of them; row 53 (arpeggio on changing chords, identical pitches, run 19) and row 15 (a 16-interval scale wave, repeat share exactly 0.40, offset 1) are the two I am least sure about.
Edition versus piece cannot be separated from notes alone: "same piece" here means the same pitches over 28 to 72 intervals against an OpenScore page, which for openscore-lieder-camera/p052 and p054 suggests (not proves) that the synthetic set contains the same lieder as those eval pages.

Totals over the 60 (the rule applied to the 60; hand-read: the 5 non-formula rows and 5 borderline formula rows, no verdict changed):

| verdict | rows of 60 | of which run rule / views |
|---|---|---|
| common formula | 55 | 12 / 43 |
| same piece | 4 | 1 / 3 |
| same tune other edition | 1 | 0 / 1 |

Totals over all 588 (the same rule, computed for every line; the 60-line sample agrees with it by construction, 55/60 = 92% against 549/588 = 93% formula):

| verdict | lines of 588 | run rule | views | histogram |
|---|---|---|---|---|
| common formula | 549 | 158 | 391 | 0 |
| same piece | 29 | 16 | 13 | 0 |
| same tune other edition | 10 | 0 | 10 | 0 |

Per rule over the 588: run 174 (158 formula, 16 same piece), views 414 (391 formula, 13 same piece, 10 other edition), histogram 0 first-match (it fired on 2 lines that run or views had already matched).
Real overlap with the eval set exists (39 of 588 lines, 6.6%; 29 + 10), but the rule that removes most lines (views, 414 matches) is the noisiest: 94% of its matches are formulas.

Table of the 60 (line excerpt = first data rows of the ekern, spines separated by spaces; answer excerpt = page and first 14 notes of its merged line, then the first 10 intervals of the shared run, which are the same on both sides by construction):

| # | line id | rule | line excerpt | answer excerpt / shared run | verdict | why |
|---|---|---|---|---|---|---|
| 1 | samples/4904021/p2-s1 | views | `4EEE 4EE 4ee 4gg# 8bL / . . 8g# / 4FFF# 4FF# 4dd# 4ff# 8b / . . 8aJ / ` | olimpic-scanned/o1842: C1 C2 G4 A#4 D5 G5 A#3 E4 G4 D5 A3 C4 F4 A4 / run: 12 21 6 3 -41 12 19 5 3 -37 | common formula | repeating accompaniment figure; shared run 17 intervals, repeat share 0.57, 10 distinct, pitch offset 6, 65 notes line vs 72 answer |
| 2 | samples/4928198/p2-s1 | views | `8c 8g 8cc 8gg 8aa# 8ggg / 8.cL 8.g 8.cc 8.ggL 8.aa# 8.ggg / 16cJk 16g ` | olimpic-scanned/o1095: A#2 E3 G3 C4 D#4 C#4 C4 G#2 C3 F3 C4 D#4 C#4 C4 / run: 7 5 4 8 -24 7 5 4 8 -24 | common formula | repeating accompaniment figure; shared run 24 intervals, repeat share 1.0, 5 distinct, pitch offset 27, 130 notes line vs 47 answer |
| 3 | samples/4985930/p2-s3 | run | `4BB 16d#LL / . 16f# / . 16b / . 16f#JJ / 8BL 16d#LL` | musicorpus-calib/c189: D3 F#3 A3 D4 A3 D3 F#3 A3 D4 A3 A4 D3 F#3 E5 / run: 2 4 -4 -2 2 4 -4 -3 3 5 | common formula | repeating accompaniment figure; shared run 18 intervals, repeat share 0.71, 8 distinct, pitch offset 9, 54 notes line vs 294 answer |
| 4 | samples/4985930/p3-s3 | run | `4F# 4A# 4r 16c#LL / . . 16f# / . . 16a# / . . 16f#JJ / 4E# 4B 2cc# 16c` | musicorpus-calib/c189: D3 F#3 A3 D4 A3 D3 F#3 A3 D4 A3 A4 D3 F#3 E5 / run: -3 3 5 -5 -3 3 5 -5 -3 3 | common formula | repeating accompaniment figure; shared run 16 intervals, repeat share 0.67, 8 distinct, pitch offset 9, 50 notes line vs 294 answer |
| 5 | samples/4987677/p2-s1 | views | `24BB 24r / 24D#LL 24F# 24d# 24d#LL 24f# 24dd# / 24D#JJ 24F# 24d# 24d#J` | olimpic-scanned/o1196: B2 D#3 F#3 B3 D#4 F#4 B2 B3 B2 B3 B2 B3 B2 B3 / run: 7 3 -22 7 3 2 7 3 -22 7 | common formula | repeating accompaniment figure; shared run 21 intervals, repeat share 1.0, 4 distinct, pitch offset 9, 171 notes line vs 128 answer |
| 6 | samples/5001945/p4-s3 | views | `8GL 8B- 8EE-L 8E- 8d-L 8e- / 8G 8B- 8EE- 8E- 8d- 8e- / 8G 8B- 8EE- 8E-` | olimpic-scanned/o1921: F2 C3 A3 C4 D#4 F4 D#3 F3 F2 C3 A3 C4 D#4 F4 / run: 12 4 3 3 2 -24 12 4 3 3 | common formula | repeating accompaniment figure; shared run 23 intervals, repeat share 1.0, 5 distinct, pitch offset -2, 108 notes line vs 77 answer |
| 7 | samples/5001945/p4-s4 | run | `1EE- 1E- 8GL 8e-L / . 8B- 8B- / . 8G 8e- / . 8B-J 8B-J / . 8GL 8e-L` | musicorpus-calib/c126: D#3 C3 F3 A#3 A#2 A#2 F3 F3 A#3 A#3 F3 F3 A#3 A#3 / run: -5 5 -5 5 -5 5 -5 4 -4 4 | common formula | repeating accompaniment figure; shared run 16 intervals, repeat share 0.79, 4 distinct, pitch offset 5, 52 notes line vs 322 answer |
| 8 | samples/5007176/p3-s2 | views | `8dL 4E- 8.b-L / 8B- . . / . . 16b-K / 8A-J 8r 8b-J / 8GL 4E- 8.ee-L` | olimpic-scanned/o2123: D4 F4 A4 D4 F4 A4 C#4 E4 G4 A4 C#4 E4 G4 A4 / run: 12 4 3 -19 12 4 3 -14 7 5 | common formula | repeating accompaniment figure; shared run 19 intervals, repeat share 0.67, 8 distinct, pitch offset -2, 113 notes line vs 80 answer |
| 9 | samples/5015521/p4-s5 | views | `8DL 8G 8B 16r / . 16dLL 16g 16b / 8D 8F# 8A 16r / . 16cJJ 16d 16f# 16a` | olimpic-scanned/o2763: E3 G3 G2 A2 B2 D3 G2 B2 C#3 F#2 A2 D3 A1 A2 / run: 5 4 3 5 4 -21 4 3 3 2 | common formula | repeating accompaniment figure; shared run 18 intervals, repeat share 0.44, 7 distinct, pitch offset -4, 107 notes line vs 74 answer |
| 10 | samples/5023662/p2-s1 | views | `4GG# 4d / 4F 4b / 8AA 8E 8c# 8a / 8r 8r / 8fL 8ffL` | olimpic-scanned/o0504: F2 C3 D#3 A3 F5 G5 A5 G5 A3 C4 D#4 F4 F5 A3 / run: 12 7 5 4 3 -31 12 7 5 4 | common formula | repeating accompaniment figure; shared run 18 intervals, repeat share 1.0, 6 distinct, pitch offset -3, 123 notes line vs 75 answer |
| 11 | samples/5043613/p2-s4 | views | `16AA-LL 4AA- 8.ee-L 8.eee- / 16E- . . / 16A- . . / 16cJJ . 16ccJk 16cc` | musicorpus-test/p318: A4 A5 A4 A5 A4 A5 A2 G3 F#3 A3 G3 B3 A4 A5 / run: 8 -27 12 3 4 8 -27 12 3 4 | common formula | repeating accompaniment figure; shared run 16 intervals, repeat share 1.0, 5 distinct, pitch offset 7, 108 notes line vs 139 answer |
| 12 | samples/5052822/p5-s3 | views | `4B- 4f 4b- 4dd 4ff 4bb- / 8B-L 8f 8b- 8ddL 8ff 8bb- / 8B-J 8f 8b- 8ddJ` | olimpic-scanned/o0975: A2 E3 A3 C#4 G4 C#5 A2 E3 A3 C#4 G4 D5 A2 E3 / run: 7 5 4 3 5 -24 7 5 4 3 | common formula | repeating accompaniment figure; shared run 17 intervals, repeat share 1.0, 5 distinct, pitch offset 17, 143 notes line vs 137 answer |
| 13 | samples/5058091/p6-s3 | views | `2r 8BL / . 8d / . 8A / . 8c#J / 4CC# 8G#L` | olimpic-scanned/o0231: E4 G#4 D4 F#4 C#4 C#5 E4 B3 D4 C#5 A3 C#5 C#4 C#4 / run: 4 -6 4 -5 12 -9 -5 3 11 -16 | same piece | long non-repeating run, identical pitches; shared run 28 intervals, repeat share 0.12, 18 distinct, pitch offset 0, 48 notes line vs 38 answer |
| 14 | samples/5069058/p2-s3 | views | `8FFL 2FF 12r / . . 12FL 12f / 8AA- . . / . . 12FJ 12f / 8C . 12FL 12f` | olimpic-scanned/o1218: B1 B2 F#3 B3 E4 F#3 B3 E4 F#3 B3 E4 F#3 B3 D#4 / run: 12 7 5 5 -10 5 5 -10 5 5 | common formula | repeating accompaniment figure; shared run 19 intervals, repeat share 0.75, 6 distinct, pitch offset 1, 111 notes line vs 122 answer |
| 15 | samples/5079487/p3-s2 | views | `EE-q . / 1E- 12r / . 12d-L 12e- 12g / . 12d-J 12e- 12g / . 12d-L 12e- ` | olimpic-scanned/o0187: C3 C4 F4 G#4 C#5 F5 B2 B3 G#4 C#5 F5 G#5 A#2 A#2 / run: 4 -7 3 5 -8 3 5 -8 3 5 | common formula | repeating accompaniment figure; shared run 16 intervals, repeat share 0.85, 5 distinct, pitch offset 1, 99 notes line vs 109 answer |
| 16 | samples/5079539/p8-s1 | run | `. cccq / 16gLL 8bb- / 16e- . / 16B- 8r / 16G .` | collabscore/p036: E2 B2 E3 E4 G3 B3 G4 E4 G4 A4 D#4 B3 F#4 A3 / run: -4 -2 -3 -7 -7 7 5 4 3 5 | common formula | repeating accompaniment figure; shared run 16 intervals, repeat share 0.4, 9 distinct, pitch offset 1, 40 notes line vs 218 answer |
| 17 | samples/5100188/p1-s3 | run | `2E 16BLL / . 16e / . 16g# / . 16eJJ / . 16BLL` | openscore-quartets-camera/p051: G#2 D#3 C5 C6 G#3 C#6 C4 D#5 C6 G#3 A#5 C3 D#3 C5 / run: 5 4 -4 -5 5 4 -4 -5 4 6 | common formula | repeating accompaniment figure; shared run 17 intervals, repeat share 0.62, 6 distinct, pitch offset 8, 73 notes line vs 370 answer |
| 18 | samples/5800627/p2-s1 | views | `8FF# 8F# 8d# 8f# 8b 8dd# / 8r 8r / 8r 8r / 4.FFF# 4.FF# 4.e 4.f# 4.a# ` | openscore-quartets-camera/p079: C6 C#6 D#2 F3 A#4 D#2 G3 A#5 C#4 A#5 A#5 C#6 D#3 D#4 / run: 12 4 3 -19 12 4 3 -19 12 4 | common formula | repeating accompaniment figure; shared run 16 intervals, repeat share 1.0, 4 distinct, pitch offset 8, 107 notes line vs 461 answer |
| 19 | samples/5800627/p2-s2 | views | `8BBL 8B 8d#L 8f# 8dd# / 8BB 8B 8d# 8f# 8dd# / 8BBJ 8B 8d#J 8f# 8dd# / ` | openscore-quartets-camera/p079: C6 C#6 D#2 F3 A#4 D#2 G3 A#5 C#4 A#5 A#5 C#6 D#3 D#4 / run: 12 4 3 -19 12 4 3 -19 12 4 | common formula | repeating accompaniment figure; shared run 19 intervals, repeat share 1.0, 4 distinct, pitch offset 6, 129 notes line vs 461 answer |
| 20 | samples/5987993/p1-s4 | views | `4GG# 4G# 4G# 4c# 4e# / 8G# 8c# 8e# 8g# 8ee# / 8r 8r / 8G# 8c# 8e 8g# 8` | olimpic-scanned/o1199: D#3 G3 C4 B4 C#4 B4 C#4 B4 C#4 B4 C#4 B4 C#4 B4 / run: 3 5 -8 3 5 -8 3 5 -8 3 | common formula | repeating accompaniment figure; shared run 18 intervals, repeat share 0.93, 4 distinct, pitch offset 6, 107 notes line vs 121 answer |
| 21 | samples/5991189/p4-s1 | run | `4BBB- 4r / 8r 8r / 32r 16r / 32FLLL . / 32B- 16dd` | olimpic-scanned/o0856: G1 G4 D3 G3 B3 D4 G4 B3 G3 D3 G4 F1 C5 A4 / run: 19 5 4 3 -3 -4 -5 -19 19 5 | common formula | repeating accompaniment figure; shared run 23 intervals, repeat share 1.0, 8 distinct, pitch offset 5, 39 notes line vs 47 answer |
| 22 | samples/6075217/p2-s1 | views | `8.E# 4.GG# 8.e#L / 16r . 16BK 16c# / 8r . 8BJ 8c# / 8.F# 4.FF# 8.f#L /` | olimpic-scanned/o1998: D#3 A#3 D#4 F#4 A#4 A#2 F3 A#3 C#4 F4 C#5 F#3 F#4 A2 / run: 7 5 4 -16 7 5 4 -16 7 5 | common formula | repeating accompaniment figure; shared run 19 intervals, repeat share 1.0, 4 distinct, pitch offset -7, 52 notes line vs 108 answer |
| 23 | samples/6125479/p6-s2 | run | `2.BB 2.B 12dL 12f# / . 12b / . 12ddJ / . 12dL 12f# / . 12b` | openscore-quartets-camera/p017: A#2 F3 G#4 D#5 A#2 A#2 A#2 D5 G#5 A#2 A#2 B2 F3 D5 / run: -7 4 3 -7 4 3 -7 5 4 -9 | common formula | repeating accompaniment figure; shared run 16 intervals, repeat share 0.77, 5 distinct, pitch offset 16, 59 notes line vs 587 answer |
| 24 | samples/6126574/p5-s1 | views | `16BBLL 16B 8.bL 8.dd# / 16F# 16B 16d# . / 16F# 16B 16d# . / 16F#J 16B ` | olimpic-scanned/o2775: E2 E3 B3 E4 A4 B3 E4 A4 B3 E2 E3 B3 E4 G#4 / run: 7 5 4 3 5 4 -28 7 5 4 | common formula | repeating accompaniment figure; shared run 20 intervals, repeat share 1.0, 5 distinct, pitch offset 2, 164 notes line vs 133 answer |
| 25 | samples/6160298/p1-s2 | views | `8EL 8BL 8d 8g# / 8EJ 8BJ 8d 8g# / 8EL 8BL 8d 8g# / 8EJ 8BJ 8d 8g# / 8E` | olimpic-scanned/o0639: A#3 F4 G#4 D5 A#3 F4 G#4 D5 A#3 F4 G#4 D5 A#3 F4 / run: 7 3 6 -16 7 3 6 -16 7 3 | common formula | repeating accompaniment figure; shared run 23 intervals, repeat share 1.0, 4 distinct, pitch offset -6, 106 notes line vs 96 answer |
| 26 | samples/6160298/p2-s1 | views | `8FFL 8AL 8c 8f / 8FJ 8AJ 8c 8d / 8r 8r / 8FL 8AL 8d / 8F# 8A 8c 8e-` | polish-scores/p067: D#4 G4 G5 A#5 A#3 G5 A#5 G5 A#5 D#4 G4 G5 D#6 A#3 / run: -9 4 5 -8 3 3 3 -9 3 3 | common formula | short stretch, few distinct values; shared run 17 intervals, repeat share 0.29, 5 distinct, pitch offset -15, 61 notes line vs 233 answer |
| 27 | samples/6205297/p3-s1 | views | `4G# 4GG# 4d# 4B# / 4G# 4GG# 4d# 4B# / 4r 4r / 4D# 4D# 4d# 4d# / 8D#L 8` | collabscore/p091: G3 B3 D5 G5 G3 G3 G4 G4 G3 G3 G4 G4 F3 F3 / run: 0 12 0 -11 0 12 0 -12 0 12 | common formula | repeating accompaniment figure; shared run 19 intervals, repeat share 0.87, 5 distinct, pitch offset -11, 52 notes line vs 224 answer |
| 28 | samples/6212196/p5-s2 | run | `16AAA-LL 8cL 8g- 8a- 8cc / 16AA-JJ . / 8r 16cL / . 16g- / 8r 16a-` | openscore-lieder-camera/p052: C3 F3 C4 D#4 A4 D#5 C3 F3 C4 D#4 A4 D#5 C3 F3 / run: 28 6 2 4 -28 16 6 2 4 -28 | same piece | long non-repeating run, identical pitches; shared run 72 intervals, repeat share 0.19, 25 distinct, pitch offset 0, 73 notes line vs 327 answer |
| 29 | samples/6212196/p5-s4 | views | `16DD-LL 2.r / 16AA- . / 16F . / 16A- . / 16B- .` | openscore-lieder-camera/p052: C3 F3 C4 D#4 A4 D#5 C3 F3 C4 D#4 A4 D#5 C3 F3 / run: 7 9 3 2 3 4 -9 9 8 4 | same piece | long non-repeating run, identical pitches; shared run 37 intervals, repeat share 0.35, 15 distinct, pitch offset 0, 38 notes line vs 327 answer |
| 30 | samples/6404394/p1-s2 | run | `. 2.r 16GGLL / . . 16DJJ / . . 16G / . . 16BLL / . . 16d` | collabscore/p164: B2 B4 F#3 B3 D#4 B3 F#4 F#5 F#3 B2 B4 B4 B5 F#3 / run: 7 5 4 3 5 4 -4 -5 -3 -4 | common formula | repeating accompaniment figure; shared run 20 intervals, repeat share 1.0, 8 distinct, pitch offset 8, 36 notes line vs 328 answer |
| 31 | samples/6404394/p6-s1 | run | `. 2.r 16GGLL / . . 16DJJ / . . 16G / . . 16BLL / . . 16d` | collabscore/p164: B2 B4 F#3 B3 D#4 B3 F#4 F#5 F#3 B2 B4 B4 B5 F#3 / run: 7 5 4 3 5 4 -4 -5 -3 -4 | common formula | repeating accompaniment figure; shared run 20 intervals, repeat share 1.0, 8 distinct, pitch offset 8, 36 notes line vs 328 answer |
| 32 | samples/6405467/p11-s2 | views | `8BBB- 8BB- 8d 8f] 8b- / 16BB-LL 16F 16B- 16dLL 16f 16dd / 16BB-J 16F 1` | openscore-lieder-camera/p035: G#2 F#3 C4 D#4 G#4 C4 D#4 G#4 C4 D#4 G#4 C4 D#4 G#4 / run: 7 5 4 3 9 -28 7 5 4 3 | common formula | repeating accompaniment figure; shared run 17 intervals, repeat share 0.8, 7 distinct, pitch offset -10, 93 notes line vs 162 answer |
| 33 | samples/6480111/p2-s1 | views | `8CCL 8C 8B-L 8c 8e 8g / 8CC 8C 8B- 8c 8e 8g / 8CC 8C 8B- 8c 8e 8g / 8C` | olimpic-scanned/o1998: D#3 A#3 D#4 F#4 A#4 A#2 F3 A#3 C#4 F4 C#5 F#3 F#4 A2 / run: 7 5 4 -16 7 5 4 -16 7 5 | common formula | repeating accompaniment figure; shared run 16 intervals, repeat share 1.0, 4 distinct, pitch offset -3, 154 notes line vs 108 answer |
| 34 | samples/6484095/p6-s1 | views | `8CCL 8C 8GL 8c 8e 8g / 8CC 8C 8G 8c 8e 8g / 8CC 8C 8G 8c 8e 8g / 8CCJ ` | olimpic-scanned/o0637: F#2 F#3 C#4 F#4 A#4 F#2 F#3 C#4 F#4 A#4 F#2 F#3 C#4 F#4 / run: 12 7 5 4 -28 12 7 5 4 -28 | common formula | repeating accompaniment figure; shared run 19 intervals, repeat share 1.0, 5 distinct, pitch offset -6, 172 notes line vs 120 answer |
| 35 | samples/6484095/p6-s4 | views | `8CCL 8C 8eL 8g 8cc / 8C 8E 8G 8c 8e 8g / 8E 8G 8c 8e 8g 8cc / 8GJ 8c 8` | olimpic-scanned/o1385: G3 B3 D4 F4 G5 F6 D6 B5 G5 G#5 A5 F5 D5 B4 / run: 3 5 4 3 5 -17 5 4 3 5 | common formula | repeating accompaniment figure; shared run 29 intervals, repeat share 0.67, 6 distinct, pitch offset 0, 121 notes line vs 72 answer |
| 36 | samples/6485233/p2-s2 | views | `4GG 4E- 4G 4B- 4e- 4g / 8BB-L 8E- 8G 8B-L 8e- 8g / 8BB-J 8E- 8G 8B-J 8` | olimpic-scanned/o1120: D#3 G#3 C4 D#4 G#4 C5 D#3 G#3 C4 D#4 G#4 C5 D#3 G#3 / run: 5 4 3 5 4 -21 5 4 3 5 | common formula | repeating accompaniment figure; shared run 22 intervals, repeat share 0.75, 6 distinct, pitch offset -5, 133 notes line vs 90 answer |
| 37 | samples/6486395/p1-s4 | views | `4AA 4E 4A 4e 4a 4cc# 4ee / 8AA 8E 8A 8e 8a 8cc# 8ee / 4AA 4E 4A 4e 4a ` | olimpic-scanned/o2775: E2 E3 B3 E4 A4 B3 E4 A4 B3 E2 E3 B3 E4 G#4 / run: 7 5 7 5 4 3 -31 7 5 7 | common formula | repeating accompaniment figure; shared run 20 intervals, repeat share 1.0, 5 distinct, pitch offset 0, 114 notes line vs 133 answer |
| 38 | samples/6486395/p2-s4 | views | `4D 4A 4d 4f# / 8D 8A 8d 8f# / 4D 4A 4d 4f# / 8D 8A 8d 8f# / 4D 4A 4d 4` | olimpic-scanned/o1998: D#3 A#3 D#4 F#4 A#4 A#2 F3 A#3 C#4 F4 C#5 F#3 F#4 A2 / run: 7 5 4 -16 7 5 4 -16 7 5 | common formula | repeating accompaniment figure; shared run 19 intervals, repeat share 1.0, 4 distinct, pitch offset 1, 83 notes line vs 108 answer |
| 39 | samples/6507219/p4-s3 | views | `8DL 8G 8cL 8f 8cc / 8D 8G 8c 8f 8cc / 8D 8G 8B 8f 8b / 8DJ 8G 8BJ 8f 8` | polish-scores/p033: C2 C3 G5 G3 E3 G5 G3 E6 C3 D6 G3 C6 D3 B5 / run: 12 9 3 5 -29 12 9 3 5 -29 | common formula | repeating accompaniment figure; shared run 19 intervals, repeat share 1.0, 5 distinct, pitch offset -13, 93 notes line vs 379 answer |
| 40 | samples/6577737/p1-s4 | views | `8F#L 8A# 8c#L 8f# 8a# 8cc# / 8FF# 8C# 8A# 8f# / 8FF#J 8C# 8A#J 8f# / 8` | olimpic-scanned/o1891: F#3 C#4 A#4 G5 D4 F#5 F#3 E4 F#4 A#4 B2 A#3 F#4 E5 / run: 7 9 8 -24 7 9 8 -24 7 9 | common formula | repeating accompaniment figure; shared run 20 intervals, repeat share 1.0, 4 distinct, pitch offset -1, 88 notes line vs 72 answer |
| 41 | samples/6583477/p2-s3 | views | `4.c 4F 4a 4cc / . 8EL 8b-L 8dd / 8B- 8CJ 8gJ 8ee / 8DL 8A 8fL 8ff / 8A` | openscore-lieder-camera/p054: F2 F3 A3 C4 A#2 A#3 D4 G2 G3 E4 A2 F3 C4 F4 / run: 7 9 3 -20 18 4 -26 10 9 9 | same piece | long non-repeating run, identical pitches; shared run 48 intervals, repeat share 0.11, 21 distinct, pitch offset 0, 49 notes line vs 181 answer |
| 42 | samples/6601058/p2-s1 | run | `16A-LL 16c- 16cc-LL 16ee- / 16e- 16a- / 16A- 16c- 16cc- 16ee- / 16e-JJ` | openscore-quartets-camera/p238: F2 G#3 C#4 F4 F5 F5 D#5 C#5 F2 G#3 C#4 F4 F5 F2 / run: -7 7 -7 7 -7 7 -7 7 -7 7 | common formula | repeating accompaniment figure; shared run 16 intervals, repeat share 0.86, 4 distinct, pitch offset 27, 134 notes line vs 623 answer |
| 43 | samples/6606089/p1-s4 | views | `8AAL 4g 4ee / 8A 8c# . / 8A 8c# 8f#L 8dd / 8AJ 8c# 8eJ 8cc# / 8AL 8c# ` | olimpic-scanned/o0639: A#3 F4 G#4 D5 A#3 F4 G#4 D5 A#3 F4 G#4 D5 A#3 F4 / run: 7 3 6 -16 7 3 6 -16 7 3 | common formula | repeating accompaniment figure; shared run 17 intervals, repeat share 0.92, 5 distinct, pitch offset 1, 125 notes line vs 96 answer |
| 44 | samples/6606089/p3-s3 | views | `8AL 8d 8aL 8ff# / 8A 8d 8a 8ff# / 8A 8d 8f# 8dd / 8AJ 8d 8f#J 8dd / 8F` | olimpic-scanned/o1207: G2 G3 B3 E4 G3 B3 E4 G3 B3 E4 G3 B3 E4 G3 / run: 12 4 5 -9 4 5 -9 4 5 -9 | common formula | repeating accompaniment figure; shared run 18 intervals, repeat share 0.93, 4 distinct, pitch offset 0, 91 notes line vs 121 answer |
| 45 | samples/6622814/p2-s1 | views | `4F 8r / . 8cL 8f 8a / 8r 8cJ 8f 8a / 4F 8r / . 8cL 8f 8a` | olimpic-scanned/o1539: C2 D#3 F#3 G#3 D#3 F#3 G#3 C#2 C#3 E3 A3 C#3 E3 A3 / run: 3 5 -8 3 5 -24 12 7 5 4 | common formula | repeating accompaniment figure; shared run 18 intervals, repeat share 0.4, 9 distinct, pitch offset 8, 73 notes line vs 83 answer |
| 46 | samples/6646781/p10-s2 | views | `4E- 4G 4B- 8e-L / . 8b- / 4E- 4B- 4d- 8g / . 8ee-J / 2A- 2c 8ccL` | olimpic-scanned/o0571: E3 G#3 B3 G#4 B4 E5 E3 A3 C#4 A4 C#5 E5 E3 G#3 / run: 4 3 5 4 3 5 -24 4 3 5 | common formula | repeating accompaniment figure; shared run 21 intervals, repeat share 1.0, 4 distinct, pitch offset -8, 125 notes line vs 105 answer |
| 47 | samples/6646808/p4-s4 | views | `8FF#L 8F# 8AL 8d 8a / 16FF#L 16F# 16AL 16d 16a / 16FF#JJ 16F# 16AJJ 16` | olimpic-scanned/o2447: C#2 C#3 A3 E4 G4 C#2 C#3 A3 E4 G4 C#2 C#3 A#3 E4 / run: 12 3 5 7 -27 12 3 5 7 -27 | common formula | repeating accompaniment figure; shared run 24 intervals, repeat share 1.0, 5 distinct, pitch offset 4, 113 notes line vs 100 answer |
| 48 | samples/6652350/p2-s3 | views | `4E- 2.FF 4A 4c 4f[ / 4E- 4A 4c . 12fL] / . . 12cc / . . 12ffJ / 6D 6B-` | olimpic-scanned/o1130: F#2 D#3 F#3 B3 F#4 F#2 D#3 F#3 B3 F#4 B4 C#5 F#2 E3 / run: 10 6 3 5 -14 6 3 5 7 5 | same tune other edition | long non-repeating run, answer a semitone away; shared run 34 intervals, repeat share 0.37, 15 distinct, pitch offset -1, 51 notes line vs 53 answer |
| 49 | samples/6772652/p6-s4 | views | `16FF#LL 8r / 16D . / 16AJJ 8r / 16c . / 8d 8g#` | polish-scores/p043: G#2 G#3 C4 D#5 D#3 D#4 G#3 C4 C5 D#3 D#4 G#3 C4 A#4 / run: 3 -3 3 -3 3 -3 3 -3 3 -3 | common formula | repeating accompaniment figure; shared run 17 intervals, repeat share 0.87, 4 distinct, pitch offset -1, 46 notes line vs 376 answer |
| 50 | samples/6810938/p2-s3 | views | `24E-LL 24B- 24e-LL 24g 24b- / 24G 24B- 24e- 24g 24b- 24ee- / 24GJJ 24B` | olimpic-scanned/o1940: B1 B2 F#3 A3 B3 D#4 A4 B4 C2 C3 G3 A#3 C4 E4 / run: 3 5 4 3 5 -17 5 4 3 5 | common formula | repeating accompaniment figure; shared run 17 intervals, repeat share 0.67, 5 distinct, pitch offset 3, 150 notes line vs 98 answer |
| 51 | samples/6877413/p1-s1 | views | `16E-LL 2EE-[ 16GLL / 16BB- . 16B- / 16E- . 16G / 16BB-JJ . 16B-JJ / 16` | olimpic-scanned/o2272: D#2 D#3 G3 D#4 A#2 A#3 D#3 G3 A#2 A#3 D#3 G3 A#2 A#3 / run: 12 -7 4 -9 12 -7 4 -9 12 -7 | common formula | repeating accompaniment figure; shared run 16 intervals, repeat share 0.75, 5 distinct, pitch offset 0, 68 notes line vs 114 answer |
| 52 | samples/6877413/p4-s4 | run | `16CLL 2EE-] 16GLL / 16BB- . 16B- / 16C . 16G / 16BB-JJ . 16B-JJ / 16CL` | olimpic-scanned/o0149: A3 E4 D4 E4 D4 E4 D4 A3 E4 C#4 E4 C#4 E4 C#4 / run: -3 3 -3 3 -3 3 -2 2 -2 2 | common formula | repeating accompaniment figure; shared run 18 intervals, repeat share 0.88, 4 distinct, pitch offset -6, 68 notes line vs 69 answer |
| 53 | samples/6885211/p1-s4 | views | `1E 1.EE 6B 6e 6g# / . . 6B 6e 6g# / . . 6B 6e 6g# / . . 6B 6e 6g# / . ` | olimpic-scanned/o1200: A3 C#4 G4 A4 C#4 G4 A4 C#4 G4 A4 C#4 G4 A4 C#4 / run: 7 5 4 -9 5 4 -9 5 4 -9 | common formula | repeating accompaniment figure; shared run 18 intervals, repeat share 0.93, 4 distinct, pitch offset -3, 151 notes line vs 115 answer |
| 54 | samples/6885263/p1-s4 | views | `4CC 4C 4c 4e- 4a- / 4BBB- 4BB- 4d- 4e- 4g 4b- / 2AAA- 2AA- 2c 2e- 2a- ` | olimpic-scanned/o1301: D3 G3 B3 F4 C3 D3 G#3 C4 F4 B2 D3 G#3 D4 F4 / run: 4 -17 5 4 6 2 -19 7 5 3 | common formula | repeating accompaniment figure; shared run 19 intervals, repeat share 0.56, 10 distinct, pitch offset 0, 72 notes line vs 104 answer |
| 55 | samples/6895581/p1-s4 | views | `2.B-[ 2.G[ 8r / . . 8e-L 8b- 8cc / . . 8e- 8b- 8cc / . . 8e- 8b- 8cc /` | olimpic-scanned/o0443: C#2 C#3 A#3 C#4 F#4 A#3 C#4 F#4 A#3 C#4 F#4 A#3 C#4 F#4 / run: 2 4 -6 2 4 -35 12 16 3 5 | common formula | repeating accompaniment figure; shared run 22 intervals, repeat share 0.68, 9 distinct, pitch offset 4, 80 notes line vs 80 answer |
| 56 | samples/6903757/p5-s1 | run | `8B-L 8g / 8c 8r / 8B- 8a / 8c 8r / 8B- 8b-` | polish-scores/p043: G#2 G#3 C4 D#5 D#3 D#4 G#3 C4 C5 D#3 D#4 G#3 C4 A#4 / run: 3 -3 3 -3 3 -3 3 -3 3 -3 | common formula | repeating accompaniment figure; shared run 19 intervals, repeat share 0.76, 4 distinct, pitch offset -3, 50 notes line vs 376 answer |
| 57 | samples/6915474/p1-s3 | views | `8D#L 8F# 8B 16r / . 8d# 8f# 8b / 16C#Jk 16E 16B . / 8C#L 8E 8B 16r / .` | collabscore/p163: E2 B4 D5 B5 E4 F4 E4 E4 E4 D5 F5 D6 F4 E4 / run: 4 3 -12 0 5 4 3 -12 0 5 | common formula | repeating accompaniment figure; shared run 17 intervals, repeat share 1.0, 5 distinct, pitch offset 0, 70 notes line vs 350 answer |
| 58 | samples/6965894/p2-s3 | views | `8.GGL 2GG 4c] 4cc] / 16EJk . . / 4r . 4B[ 4b[ / 8.FF#L 2FF# 4B] 4b] / ` | collabscore/p047: C3 C4 G4 E5 C3 C4 G4 E5 C3 C4 G4 E5 C3 C4 / run: 12 4 3 -19 12 4 3 -19 12 4 | common formula | repeating accompaniment figure; shared run 21 intervals, repeat share 0.71, 8 distinct, pitch offset -3, 93 notes line vs 97 answer |
| 59 | samples/7074684/p3-s3 | views | `4.BB# 8r / . 8G#L 8d# 8f# / . 8G#J 8d# 8f# / 4.C# 8r / . 8G#L 8c# 8e` | collabscore/p048: D3 F#3 A3 D4 D3 D4 F#4 A4 B2 D4 F#4 B4 B3 D4 / run: 3 5 7 -15 3 5 7 -15 3 5 | common formula | repeating accompaniment figure; shared run 16 intervals, repeat share 0.92, 5 distinct, pitch offset -3, 104 notes line vs 90 answer |
| 60 | samples/7163985/p2-s1 | views | `2EE-] 2E- 8gL 8b- 8ee- / . 8e- 8g 8b- / . 8B- 8e- 8g / . 8B- 8e- 8g / ` | olimpic-scanned/o1107: F#3 A#3 E4 F#4 F#5 F#3 A#3 E4 F#3 G#3 E4 F#4 F#5 F#3 / run: 4 3 5 4 -16 4 3 5 4 -16 | common formula | repeating accompaniment figure; shared run 22 intervals, repeat share 1.0, 4 distinct, pitch offset -8, 127 notes line vs 152 answer |
