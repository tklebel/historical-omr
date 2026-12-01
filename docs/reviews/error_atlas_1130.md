# Error atlas: every wrong note per model, OLiMPiC tuning and SMB dev2 (#143)

Mathias, 2026-11-30, revised 2026-12-01 after a cold stickler review (findings and fixes in the section "Revision 2026-12-01" at the end). Our own analysis next to ops/error_anatomy.py. OMR-NED (eval/harness.py) stays the project's score; nothing here changes it. No ledger rows.

## What it is
- `analysis/error_atlas.py` compares every prediction with the true MusicXML note by note. Bars are paired by position (by content when the bar counts differ). Onset groups inside a bar and staff are aligned as sequences, so one wrong length is one mistake and not a shift of every later note. Every wrong true note or rest gets exactly one kind: tuplet lost (split by whether the true score marks the tuplet number), tuplet added, dot, half or double length, wrong beat, accidental, accidental from a misread key, octave, octave under 8va, one or more staff steps off, chord tone missing or added, note or rest missing or added, right note on the other staff, line start (key, time, clef, bar count). Only pitch, length and beat are compared: voices, ties and marks are not. Notation marks are counted per bar (Thomas Klebel's table: dynamics, hairpins, words, tuplet marks, slurs, beams, ties, articulations and more).
- `analysis/error_atlas_site.py` writes the data for `analysis/error_atlas_tool.html`, a local page: a chart of the mistakes by kind for every model on top, folders of kinds, every place a kind occurs, and for each place the scan, the true score and the prediction engraved with the wrong notes coloured. One page holds both sets (`data_olimpic/`, `data_smb/` next to the html; not in git, the SMB pages are CC BY-NC). Copy with data: /data/nfs/datasets/historical-omr/shared/error_atlas_1130/index.html.
- **One-file version, no download of data folders:** `docs/error_atlas_olimpic.html` (48 MB). Download it and open it in a browser; it works offline. OLiMPiC tuning only, the best model with predictions on the NFS (hero1.mix50.s0.avgB, averaged weights) against the true score, with homr 0.7.1 to compare. Scans at half size (grey WebP); data, scans and the Verovio engraver are embedded. SMB dev2 is not in it (CC BY-NC, research use only): the full atlas with all models and SMB is on the lab NFS (above). Built by `analysis/error_atlas_bundle.py`.
- `analysis/error_atlas_table.py` writes the per-line table docs/reviews/error_atlas_lines_1130.tsv: one row per set, line and model with OMR-NED of the result file, printed true notes, true notes wrong, `no_output` (1 when the model gave no usable output), then the count of every kind in its unit (true notes or rests; added notes and rests for the "added" kinds; bars, lines, staves; marks for the element kinds). New kinds are appended as new columns at the end; earlier columns keep their place.
- `analysis/error_atlas_complement.py` prints where homr is right and a model is wrong (table below).
- Checks: the true score against itself gives 0 mistakes on all 1,396 OLiMPiC and all 909 SMB lines. For every model correct + wrong + not read = all printed true notes (78,948 OLiMPiC, 57,121 SMB). The OMR-NED column equals ed/numsyms of the result file on every row and every pooled value reproduces. A cold review re-verified about 40,000 one-to-one records of the timing and pitch kinds with an independent parser (0 violations) and read about 30 records against the XML and 5 against scans.
- `ops/error_anatomy.py` also searches `ERROR_ANATOMY_PRED_ROOTS` (colon separated) for predictions, so it runs from accounts that cannot read train/runs.

## Models in the atlas (one random start each)
| model | source of predictions | OLiMPiC OMR-NED | SMB dev2 OMR-NED |
|---|---|---|---|
| homr 0.7.1 | project run (OLiMPiC; o0765 has no output), our run on hel (SMB, CPU, pip release, 909 of 909 with output) | 0.2016 | 0.2668 (ours, not a ledger row) |
| round C s0 (beat2.agerender.s0) | decoded on hel from the shared last.pt | 0.1967 | 0.1641 |
| musvit40k.ft s1 (the start hero 1 builds on) | /data/nfs/datasets/historical-omr/runs/musvit40k.ft.s1 | 0.1752 | 0.1236 |
| musvit40k.ft s0 | /data/nfs/datasets/historical-omr/runs/musvit40k.ft.s0 (SMB converted on hel from its LMX rows) | 0.2096 | 0.1348 |
| hero1.mix50 s0 @96k (LMX-plus) | /data/nfs/datasets/historical-omr/runs/hero1.mix50.s0.step96000 (SMB converted on hel from its LMX-plus rows; 864 of 909 lines copied) | 0.1566 | 0.1173 |
| hero1.mix50 s1 @96k, greedy and beam 8 + bar-sum rerank | /data/nfs/datasets/historical-omr/runs/hero1.mix50.s1.step96000 and ….beam8rerank.txt | 0.1390 / 0.1170 | 0.1070 / 0.0998 |
| hero1.mix50 s0 averaged weights (avgB) | /data/nfs/datasets/historical-omr/runs/hero1.mix50.s0.avgB | 0.1199 | 0.0937 |

Hero 1 checkpoints are added as they are scored (#143).

## What the counts say
Share of printed true notes read right, and the split of the mistakes of the four groups (true notes and rests, plus added notes and rests; whole bars left out) by group:

| model | set | notes right | Timing | Pitch | Harmony | Missing or extra | largest kinds |
|---|---|---|---|---|---|---|---|
| homr 0.7.1 | OLiMPiC | 93.6 % | 49 % | 26 % | 11 % | 14 % | tuplet lost 1,454 + 501 with no number in the truth (+ 252 tremolo notes), accidental from key 466 |
| round C s0 | OLiMPiC | 86.8 % | 54 % | 15 % | 13 % | 17 % | tuplet lost 3,812 + 707, tuplet added 1,080 |
| musvit40k.ft s1 | OLiMPiC | 87.1 % | 55 % | 16 % | 11 % | 18 % | tuplet lost 3,620 + 1,295, note added 967 |
| musvit40k.ft s0 | OLiMPiC | 83.8 % | 57 % | 17 % | 10 % | 17 % | tuplet lost 4,968 + 2,521, note added 987 |
| homr 0.7.1 | SMB | 89.2 % | 57 % | 14 % | 9 % | 21 % | tuplet added 2,617, tuplet lost 759, note missing 623 |
| round C s0 | SMB | 90.2 % | 38 % | 16 % | 14 % | 32 % | tuplet lost 1,159, note added 1,123, tuplet added 1,026 |
| musvit40k.ft s1 | SMB | 93.7 % | 39 % | 17 % | 13 % | 31 % | tuplet lost 768, note missing 523, note added 456 |
| musvit40k.ft s0 | SMB | 92.4 % | 36 % | 22 % | 13 % | 28 % | tuplet lost 1,235, note missing 579, note added 424 |

Tuplet counts are true notes and rests. "No number in the truth" means the true score's tuplet has `show-number="none"` or carries no tuplet mark; on SMB the truth has no tuplet marks at all, so every SMB tuplet is in that kind whether or not the scan prints a number. Two-note tremolos (time modification 2:1 or a two-note `<tremolo>` mark; 353 printed true notes on the OLiMPiC tuning lines, none on SMB) are their own kind and not counted as tuplets.

1. Tuplets are the largest single kind for every strong model on OLiMPiC. Two cautions before this is read as "the models cannot read tuplet numbers":
   - Many of these tuplets have no number printed in the scan. In the truth 30 % of tuplet notes (tremolos left out) sit in tuplets marked `show-number="none"`. In a reviewer's sample of 12 random lines where MuSViT s0 loses truth-"shown" tuplets, 7 lines print no tuplet number at all (82 % of the lost notes in that sample; a sample, not a measured rate). Much of "tuplet lost" is an implied tuplet (beamed in threes, no 3) that the model writes as printed, while the truth (and homr) infer the metre.
   - The block comes from few songs. OLiMPiC tuning has 100 songs; song 4985990 (24 lines) alone holds 46 % of round C's and 48 % of s1's lost tuplet notes and rests, and 2 songs hold half of each of our models' lost tuplets. Song-level spread is large.
2. On SMB dev2 MuSViT reads the most notes right of all models (s1 93.7 %, s0 92.4 %). The two MuSViT starts differ on OLiMPiC (87.1 % and 83.8 %; 4,915 and 7,489 lost tuplet notes and rests), but the gap comes mostly from three songs (6474359, 6389103, 4985990) and one start each: not a stable property of the encoder.
3. homr 0.7.1 writes no beams, hairpins, words, pedal or octave lines. It writes 1,323 ties against 3,182 in the OLiMPiC truth (a count ratio of 42 %, not a recall). 38 % of its OMR-NED edits on OLiMPiC and 43 % on SMB are "wrong flag/beam".
4. On SMB, "missing or extra" is partly placement, not dropped notes: 295 to 351 true notes per model are the right note on the other staff (kind "staff_swap", a lower bound: the same pitch on the other staff at another beat stays missing plus added; the SMB truth puts cross-staff notes by hand). Treble/bass confusion (missing and added at the same beat and length, exactly 12 staff steps apart) is a further 59 to 230 per model of ours on SMB (homr 47) and 64 to 155 on OLiMPiC (homr 65), counted as missing plus added.
5. "Note added" is lumpy: 149 of MuSViT s0's 987 added notes on OLiMPiC come from one line (o0039: 9 true bars, 45 predicted) and 148 of s1's 967 from o0621.

## Where homr is right and we are wrong
True notes only (rests listed apart), lines where both gave output, homr 0.7.1 against each model. "Base rate" is homr's share of right notes on those lines: what "right in homr" would be if the two models' mistakes were independent.

| set | model | wrong true notes (rests) | right in homr | homr base rate | largest kinds among those (the model's kind) | homr wrong, model right |
|---|---|---|---|---|---|---|
| OLiMPiC | round C s0 | 10,391 (1,389) | 7,786 (75 %) | 93.7 % | tuplet lost 2,760 + 391 with no number in the truth, tuplet added 870, chord tone missing 685, accidental 598, wrong beat 522 | 2,357 |
| OLiMPiC | musvit40k.ft s1 | 10,198 (666) | 8,079 (79 %) | 93.7 % | tuplet lost 2,715 + 1,059, tuplet added 790, accidental 642, chord tone missing 504 | 2,843 |
| OLiMPiC | musvit40k.ft s0 | 12,765 (749) | 10,239 (80 %) | 93.7 % | tuplet lost 3,786 + 2,053, one staff step 755, accidental 732, chord tone missing 679 | 2,436 |
| SMB dev2 | round C s0 | 5,589 (484) | 3,316 (59 %) | 89.2 % | tuplet added 775, tuplet lost 628, note missing 330, half or double 318 | 3,877 |
| SMB dev2 | musvit40k.ft s1 | 3,590 (449) | 1,890 (53 %) | 89.2 % | tuplet lost 403, tuplet added 293, half or double 264, note missing 223 | 4,450 |
| SMB dev2 | musvit40k.ft s0 | 4,362 (464) | 2,411 (55 %) | 89.2 % | tuplet lost 674, note missing 302, half or double 293, one staff step 254 | 4,199 |

- On OLiMPiC homr is right on three quarters of the notes our models get wrong. That is below homr's base rate (93.7 %): the mistakes are positively correlated, not complementary in the strict sense. Lost tuplets are the largest block (40 % of round C's, 47 % of s1's, 57 % of s0's notes that homr has right), and many of them are implied tuplets (point 1 above): homr gets them by inferring the metre, not by reading a printed number.
- Where homr is wrong and we are right on OLiMPiC: tuplets again (round C 435, s1 598 + 240 with no number in the truth, s0 400) plus tremolo notes (round C 159, s0 199, s1 162), and accidentals from a misread key (369 to 424; homr reads a key wrong and every note follows).
- On SMB the direction differs: homr adds tuplets (2,117 to 2,452 of its wrong notes are right in our models).
- What a line selector could gain, measured on OMR-NED from the result files (the choice uses the truth, so these are upper bounds, not a selector result):

| set | model | model alone | best of model and homr per line (oracle) | homr on every line with a tuplet in the truth | tuplet lines (n): homr / model |
|---|---|---|---|---|---|
| OLiMPiC | round C s0 | 0.1967 | 0.1210 | 0.1809 | 314: 0.2785 / 0.3340 |
| OLiMPiC | musvit40k.ft s1 | 0.1752 | 0.1117 | 0.1574 | 314: 0.2785 / 0.3402 |
| OLiMPiC | musvit40k.ft s0 | 0.2096 | 0.1241 | 0.1603 | 314: 0.2785 / 0.4567 |
| SMB dev2 | round C s0 | 0.1641 | 0.1310 | 0.1696 (worse) | 171: 0.2822 / 0.2572 |
| SMB dev2 | musvit40k.ft s1 | 0.1236 | 0.1038 | 0.1430 (worse) | 171: 0.2822 / 0.1910 |
| SMB dev2 | musvit40k.ft s0 | 0.1348 | 0.1131 | 0.1459 (worse) | 171: 0.2822 / 0.2320 |

  "Line with a tuplet in the truth" is any `<time-modification>` (27 of the 314 OLiMPiC lines have only tremolos). On OLiMPiC tuplet lines the OMR-NED gap is much smaller than the note counts suggest, because 38 % of homr's edits are missing beams. A rule "homr on tuplet lines" helps on OLiMPiC and hurts on SMB.

## Hero 1: hero1.mix50.s0 at step 96,000 (added 2026-12-01)
**Update 2026-12-01 11:45Z:** the full SMB file (909 rows, converted folder) is now copied. The 864 lines converted on hel give byte-identical atlas records; the 45 new lines replace the "no output" rows (only those 45 rows of the per-line table changed). On all 909 SMB lines hero reads 94.8 % of the notes right; homr is right on 1,247 of its 2,993 wrong notes (42 %, base rate 89.2 %), and homr wrong where hero is right 4,404. The 864-line numbers below stay as written.

Ruggero's pick of the night (#143, 02:19Z): the best hero checkpoint so far, one start, LMX-plus target (writes dynamics, hairpins, pedal). OLiMPiC predictions as copied; SMB converted on hel from its LMX-plus rows with train/predict_smt.py's converter (a cold review re-converted and re-scored both sets: byte-identical files, every page equal to the result file). The copied SMB file has 864 of 909 lines; on those 864 my conversion scores 0.1151913, the same as the result file's pages. The other 45 lines (12 songs, pooled OMR-NED 0.155 in the result file) are missing. In the per-line table and on the page they show as "no output" with every note wrong, although the model gave output; their omr_ned column is the result file's value. Until the rows are copied, every SMB hero number below is on the 864 lines, and the comparison models are given on the same 864 lines.

Hero is a 96,000-step checkpoint of a running job (a later checkpoint will be picked), chosen as best so far on these same tuning sets, with a different data mix and target than musvit40k.ft. One start each: the two musvit40k.ft starts (s0, s1) show how far one start can move.

| set | model | OMR-NED | notes right | Timing | Pitch | Harmony | Missing or extra | largest kinds |
|---|---|---|---|---|---|---|---|---|
| OLiMPiC | hero1.mix50 s0 @96k | 0.1566 | 87.9 % (s1 87.1 %, s0 83.8 %) | 55 % | 17 % | 12 % | 16 % | tuplet lost 3,987 + 1,221 with no number in the truth, chord tone added 809, accidental 745 |
| SMB dev2, 864 lines | hero1.mix50 s0 @96k | 0.1152 (all 909: 0.1173) | 95.0 % (s1 93.9 %, homr 89.2 % on the same lines) | 27 % | 23 % | 17 % | 33 % | tuplet lost 433 (no number in the truth; s1 522 on the same lines), note missing 388 (s1 514), right note on the other staff 376 |

- Tuplets: no measurable change. Share of the 11,109 OLiMPiC true tuplet notes and rests read right: hero 48.6 %, s1 51.4 %, s0 27.3 %, round C 55.0 %, homr 80.3 %. Song 4985990 holds 43 % of hero's lost ones. Hero adds 258 tuplets on OLiMPiC (s1 884, s0 103) and loses 1 tremolo note (s1 44, s0 9): within the spread of the two musvit40k.ft starts. The 45 missing SMB lines are tuplet-heavy (a third of s1's lost SMB tuplets sit there).
- Fewer added notes: 589 on OLiMPiC (s0 987, s1 967; no single line above 28).
- Directions: hero writes them, musvit40k.ft does not. Per-bar counts on OLiMPiC (the count of marks per bar, value not compared): missing dynamics 1,697 to 360 (158 added), hairpins 1,176 to 296 (94 added), pedal 1,147 to 576 (70 added). Words (646) and octave lines (69) are still all missing. Comparing the dynamic's value as well, hero has 1,149 of 1,697 right; homr has 1,269 right (per-bar counts: 334 missing, 55 added), so homr reads dynamics at least as well. The SMB truth has no dynamics, hairpins or pedal (0 tags in the 909 files), so hero's 1,379 dynamics, 333 hairpins and 312 pedal marks on the 864 SMB lines count as added; homr adds 1,363 dynamics on the same lines.
- Where homr is right and hero is wrong (notes only, lines where both gave output): OLiMPiC 7,146 of hero's 9,503 wrong notes (75 %, homr base rate 93.7 %); lost tuplets are 3,768 of those (53 %). homr wrong and hero right: 2,605 (tuplets lost 427, accidentals from a misread key 419, half or double 314, tremolos 205). SMB, 864 lines: 1,039 of 2,724 (38 %, base rate 89.2 %); homr wrong and hero right 4,203 (homr's added tuplets 2,389). Same 864 lines for the others: s1 1,661 of 3,304 (50 %), reverse 4,245; s0 2,158 of 4,038 (53 %), reverse 4,008; round C 3,006 of 5,193 (58 %), reverse 3,701.
- Line selector upper bounds as above: OLiMPiC 0.1566 alone, best of hero and homr per line 0.1034, homr on the 314 tuplet lines 0.1449 (tuplet lines: homr 0.2785, hero 0.3208). SMB (909 lines, result files) 0.1173 alone, oracle 0.1032 (s1 0.1038, so hero's SMB lead nearly vanishes there), homr on the 171 tuplet lines 0.1381 (worse; tuplet lines homr 0.2822, hero 0.1841).
- In the per-line table the hero rows sit after each set's block of the other models (not at the end of the file); the other rows and all columns are unchanged.
- Cold review of this section: /data/scratch/mangermaier/omr_err/stickler_hero/REPORT.md (no critical; the corrections above are from it). It also found the older sentence "136 of s1's 967 added notes from o0621" should read 148.

## Best decode: hero1.mix50.s1 at step 96,000, greedy against beam 8 + bar-sum rerank (added 2026-12-01 about 11:00Z)
The lowest OLiMPiC score with predictions in /data/nfs/datasets/historical-omr/runs/<model>/pred/ (#166) is hero1.mix50.s1.step96000.beam8rerank.txt: OLiMPiC 0.1170, SMB 0.0998. The best mean over both sets, the averaged weights hero1.mix50.s0.avgB (0.1199 / 0.0937), has no predictions there yet. To show what the decode changes, the same start's greedy output (hero1.mix50.s1.step96000: 0.1390 / 0.1070) is in the atlas too. One start, rule tuned on these lines ("txt" is the text-scorer variant of #165, about 0.001 from the plain rerank).

| set | model | OMR-NED | notes right | Timing | Pitch | Harmony | Missing or extra |
|---|---|---|---|---|---|---|---|
| OLiMPiC | s1 @96k greedy | 0.1390 | 89.1 % | 53 % | 19 % | 12 % | 16 % |
| OLiMPiC | s1 @96k beam 8 + rerank | 0.1170 | 91.2 % | 48 % | 21 % | 13 % | 18 % |
| SMB dev2 | s1 @96k greedy | 0.1070 | 95.3 % | 30 % | 16 % | 17 % | 37 % |
| SMB dev2 | s1 @96k beam 8 + rerank | 0.0998 | 95.7 % | 28 % | 16 % | 18 % | 38 % |

- What the rerank fixes on OLiMPiC: lost tuplets 3,166 to 2,289 and 861 to 499 with no number in the truth, missing tuplet marks 771 to 563, notes missing 584 to 487, notes added 343 to 271, accidentals from the key 267 to 201. On SMB: added tuplets 228 to 140, added notes 388 to 336.
- What it breaks: 162 OLiMPiC lines get worse (488 better), 24 by more than 0.05 OMR-NED. The worst are lines where the bar sum pushes a near-right line into tuplets: o0946 goes from 0.0016 to 0.7644 with 53 added tuplet notes, o0418 from 0.21 to 0.79 with 29. On 7 of the 24 lines added tuplet notes go from 67 to 210. On SMB 93 lines get worse (235 better), none by added tuplets; the worst, smb__chopin__prelude28_23__prelude28_23_2-s2, goes from 0.44 to 0.76 with 32 octave errors instead of 12.
- homr against the rerank (notes, lines where both gave output): homr is right on 4,944 of its 6,928 wrong OLiMPiC notes (71 %, base rate 93.7 %), lost tuplets 1,415 + 429 of those; homr wrong and the rerank right 2,978. SMB: 932 of 2,440 (38 %); reverse 4,642.
- Even after the rerank lost tuplets are the largest kind on OLiMPiC. The rerank's failure mode is the opposite one: tuplets invented to make bars add up.

## Averaged weights: hero1.mix50.s0.avgB (added 2026-12-01 about 11:40Z)
The best model with complete predictions in /data/nfs/datasets/historical-omr/runs/<model>/pred/ at 11:35Z: the average of the kept weights of hero1.mix50 start 0 (#164), greedy decode. OLiMPiC 0.1199, SMB 0.0937 (result files; the per-line table and the page reproduce both, every line equal). Its reranked version (avgB.beam8rerank, OLiMPiC 0.1019) has no predictions there yet. The page opens on this model, compared with homr 0.7.1.

| set | notes right | largest kinds (true notes and rests) | homr right where it is wrong (notes) |
|---|---|---|---|
| OLiMPiC | 91.3 % (homr 93.6 %) | tuplet lost 3,058 + 1,262 with no number in the truth, accidental, chord tone missing | 4,876 of 6,840 (71 %, base rate 93.7 %); homr wrong and avg right 2,998 |
| SMB dev2 | 96.4 % (homr 89.2 %) | tuplet lost 492 (no number in the truth), right note on the other staff 413, note missing 238 | 598 of 2,030 (29 %); homr wrong and avg right 4,718 |

Lost tuplets stay the largest kind. A post-decode rule that infers tuplets from bar lengths (ops/tuplet_restore.py, T198, not adopted in D-2026-11-25-a) lowers this model from 0.1199 to 0.1004 on OLiMPiC and from 0.0937 to 0.0863 on SMB (tuning lines, one start, not audited; lines without tuplets 0.0633 to 0.0628 and 0.0787 to 0.0803).

## Automatic refreshes
The atlas follows the best scored model with predictions (watcher every 15 minutes).
- 2026-12-01 12:51Z automatic refresh: best scored model hero1.mix50.s0.avgB.beam8rerank.vreset (OLiMPiC 0.0948, SMB 0.0807, result files) added to the atlas and to docs/error_atlas_olimpic.html (numbers in the sections above are not updated automatically).
- 2026-12-01 12:56Z automatic refresh: best scored model hero1.mix50.s0.avgB.beam8rerank.vreset (OLiMPiC 0.0948, SMB 0.0807, result files) added to the atlas and to docs/error_atlas_olimpic.html (numbers in the sections above are not updated automatically).

## Limits
- The kinds are a heuristic alignment, not the scorer. Voices, ties and marks are not compared.
- Some marks of the OLiMPiC truth are not printed in the scans (about 15 % of bars with dynamics in a sample; tuplet numbers often, see point 1).
- The SMB dev2 truth (all 909 files, counted 2026-12-01) has no slurs, dynamics, hairpins, pedal marks, text directions, octave lines, tuplet marks, ornaments, arpeggios or tremolos, although the scans print them; it does have articulations (6,955), fermatas (112), ties (1,667), beams, grace notes (486) and tuplet lengths (3,988 notes with a time modification in 171 lines). So every such mark a model writes counts as added and none can be missing; the page says so on SMB next to those kinds, the element table and the chart. It also carries a time signature on every line (`time_missed` is 851 lines for all our models, the same 58 lines print one), lacks the key in 14 files (Beethoven sonata31_1, printed with 4 flats; with two lines whose key comes after the first note, 15 lines give key records) and puts cross-staff notes by hand, not by print (#146 item 4). 13 SMB lines have a bar-count difference in all four models. These parts of the SMB counts are truth properties.
- Single random starts; song-level spread is large (point 1).
- Rests in true bars that a prediction lacks get no record and count as right (small).
- SMB `time_missed` (851 lines) is the same for all our models and carries no model information.
- On six OLiMPiC lines (o0350, o0379, o0663, o0678, o0814, o0936) and five SMB lines (Ravel sonatine 3, Scarlatti 2) the truth sets two clefs on a staff before its first note; the head is the later one, so a model that prints the first and writes the change late gets a clef record there (homr on o0350, o0379, o0678, o0936).
- Token classes of ops/error_anatomy.py are not valid for homr (its output linearized to LMX gives class error rates above 1).

## Revision 2026-12-01 (three cold reviews: stickler_rev2/REPORT.md as well; /data/scratch/mangermaier/omr_err/stickler_final/REPORT.md and stickler_rev/REPORT.md)
No critical finding in either; counting, invariants, the complement and the oracle tables reproduced. Fixed:
- Reader: the line-start clef and key of each staff are the last ones set before the staff's earliest onset in bar 1, or at that onset but before its first note in the file. Before, a clef change at the end of bar 1 became the head clef (81 to 88 false SMB "clef wrong" records per model; one more on smb__beethoven__sonata01_4__sonata01_4_1-s2, where a later voice comes first in the file). Now 28 to 32 per model on SMB, most of them staves the truth gives no clef in bar 1.
- Tuplet lengths rounded by the divisions (9:8 32nds as 53/480 against 1/9) now compare equal: 98 false homr "other wrong length" notes on six lines (o1228, o1220, o1225, o1231, o1223, o1227) are gone (homr OLiMPiC 93.5 % to 93.6 %).
- New kinds: "tuplet without a number in the true score read as plain notes" (split from "tuplet read as plain notes"; the tuplet state is kept per voice, so cross-staff tuplets keep one state), "two-note tremolo read with plain lengths" (before, tremolos counted as tuplets: 252 of homr's lost "tuplets"), and "right note written on the other staff" (a missing note and the same pitch added at the same beat of the same bar on the other staff; not paired with notes from added bars; the texts of the remaining records are rebuilt).
- The homr comparison separates notes from rests and states the base rate; the earlier "true notes" numbers (e.g. 11,780 for round C) included rests. "Tuplet numbers" is replaced by "lost tuplets, many implied".
- Counts of "note read as a rest" and "rest read as a note" are true notes or rests (were the larger of true and predicted).
- The TSV flag column is renamed `no_output` (it had the same name as the kind column `line_failed`); new kinds are appended as columns. Record order is deterministic.
- Model labels and colours for round C starts 1-2 (beat3.agerender), hero, both40k and combo40k runs; the page shows the new kinds next to their relatives.
- Third review: the head-clef rule now ignores a clef set at the staff's earliest onset after its first note in the file (two false clef records, o0356 and smb hummel prelude67_20_1-s0); a single-note tremolo inside a real tuplet stays a tuplet (o0957); the tremolo count is 353 on the tuning lines (579 was over all files in the truth folder). The engraver logs harmless warnings on tremolo bars.
