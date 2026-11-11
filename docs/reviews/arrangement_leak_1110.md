# Arrangement leak probe (ledger T64, D-2026-11-10-e item 3), 2026-11-10

Worker report, unaudited. Question: how well does the leak chain (v1, v2, v1b, work key) catch other versions of eval works that sit in the no-dedup PDMX pool? Round 2 (Manager ruling) is first, round 1 (kept as history) follows.

## Round 2 result

works searched: 221 by title and 221 by melody
caught-title: 3 of 4
caught-melody: 4 of 4
planted unchanged: 48 of 50
restated 2026-11-11 (cold read): caught per version: 9 of 19 versions that have builder lines; caught per line: 28 of 105 lines; the 'caught-title: 3 of 4' above counts eval works with at least one caught version (Brahms Wiegenlied has 7 versions found, 5 with builder lines, 0 caught); pool 182,842 scores (the 182,845 of D-2026-11-10-e minus the 3 rows the work key removes at selection)
explained: planted/ident/o0226 stays in: the kern parse of the line gives ONE part (the staff split `*^` in the ekern merges both voices into one melodic line of 31 notes) while the eval answer parsed from MusicXML has TWO parts (28 and 11 notes); the line has 25 interval 6-grams, the eval answer 27, and the two sets share 0. v1 therefore judges the line (25 >= 20 grams), finds containment 0.0 and passes it; v1b skips every line v1 judged (`if len(g6) >= MIN_GRAMS: return "judged_by_v1"` in ops/leak_check_lines_v1b.py check()); v2 uses the same parse and returns no verdict. A gap of the chain (train/leak_check_lines.py check, ops/leak_check_lines_v1b.py check, firewall.keys.melodic_lines on a spine-split ekern), not of the probe.
explained: planted/ident/o2411 stays in: the line has 7 interval 6-grams (< 20), so v1 cannot judge it; v1b calls it judged because one melodic line has 20 notes (>= 17), but that line is the pattern 3,3,3,-9 repeated, which has 2 distinct interval values, and ops/leak_check_lines_v1b.py stretches() keeps only 16-interval runs with at least MIN_DISTINCT = 4 distinct values, so the line yields no stretch and judge() returns 0.0 (clean) instead of "unjudgeable"; the second line has 9 notes. A gap of the chain (v1b judge(): unjudgeable is decided by length only, not by whether any stretch survives the distinct-value filter). Its own eval answer has the same two lines, so an exact copy cannot be matched by v1b at all.
barrier drops: 15 of 182842

M counts eval works with at least one hand-verified other version. Title search with both search bugs fixed finds M = 4 (Brahms Wiegenlied Op.49 No.4, Schubert Ave Maria D.839, Saint-Saens Danse macabre, Haydn The Mermaid's Song), 13 versions. Melody search (top 100 candidates) finds M = 4 (Haydn Mermaid's Song, Danse macabre, Schubert Ave Maria, and the God Save the King tune of a CollabScore page), 27 versions; the God Save the King versions are the same TUNE in other arrangements (anthem copies, composer unknown), not the same setting, and are counted with that label.

### What changed since round 1 (words; the tables below are pasted from tool output)

1. Control gap. The unchanged control slips through for 2 of 50 pages; both are gaps of the chain, written above with the failing rule. I did not edit the chain. To size the gap I ran the unchanged eval answer of every OLiMPiC-scanned eval page (2,472) through the same chain (ops/arrangement_probe/controls_all.py, 50 pages did not convert: musicxml2hum crash, no note data, spine count mismatch). Result in the controls tables below: 44 of 2,422 unchanged eval lines stay in the training set (1.8%), 14 because v1 judged a line with 20 or more grams and found too little of it in its own answer (7 of these also have a different part count in the kern parse), 30 because the line has fewer than 20 grams and v1b judged it clean. n=1 build, not a rate with a confidence interval. Planted-line groups in round 1 and in the rerun give identical numbers (Table R2-3), since the transformations leave the interval content unchanged.
2. Search bugs. (a) surname() on "Johannes Brahms (Op.49 No.4 1868)" returns 1868: probe-side surname2 drops parenthesised text and tokens with digits and takes the last alphabetic token; composer text without a space ("Franz SchubertArr. Robert W. Hudson") is matched by token prefix. (b) Set title against song title: aliases are the song name from the OpenScore path (round 1 mis-split titles that contain commas: "07 The Mermaid's Song, Hob.XXVIa25" became "Hob.XXVIa25"), the 'name' field of the OLiMPiC split yaml where present, the text in parentheses and the part before the first comma ("Ellens Gesang III, D.839 (Ave Maria)" gives "Ave Maria"). A curly apostrophe is replaced by an ASCII one on both sides. Effect: the Haydn Mermaid's Song version and a third Schubert Ave Maria (65 bars, composer text with the glued "Arr.") are found by title; round 1 had missed both.
3. Melody search (ops/arrangement_probe/melody_search.py). Both sides read with the same fast reader (xml.etree, no music21): per part two lines, notes in document order (chord = highest note) and the top voice (highest pitch among notes starting together); intervals; 6-grams (as the chain) and 8-interval runs with at least 3 distinct values. Per eval work: all gt pages, all parts, both lines. A pool score is a candidate for a work when it shares at least 3 eight-runs and at least 4 six-grams, and both containments (6-grams, 8-runs, each over the smaller set) are at least 0.10 with at least 8 grams in the smaller set (v1 needs 0.25 and 20 grams, so this is looser on every count). 182,842 pool scores read, 0 unreadable; 13,075 pairs pass; ranked by (shared 8-runs) x (8-run containment), best eval work per pool score, top 100 pool scores hand-checked with the longest shared run of identical intervals, key, time and bars (table below). Recall check against the title search: the melody top 100 holds 4 of the 13 title-found versions (Danse macabre x2, Mermaid's Song, the 65-bar Ave Maria); it misses the 6 Wiegenlied copies, the Lullaby and the two shorter Ave Maria, because the melody-only copies hold few grams. So the melody search is not a superset of the title search; M is the union I could verify.
4. Barrier. "Composer and alias title match an eval work, whatever the content" drops 15 of the 182,842 pool scores (9 of the 42,409 dedup pool). Hand check of all 15: 13 are true versions, 2 are false drops. It covers 13 of the 36 verified versions (the 23 God Save the King tune copies have no composer and escape it).

### Round 2 tables (pasted from tool output; out/ files named under each)

#### Controls: all OLiMPiC-scanned eval answers (out/controls_report.md, out/controls_counts.log)

## Controls: unchanged eval answers of all OLiMPiC-scanned eval pages

| tier | lines converted | excluded (match) or dropped (cannot judge) | kept in the training set |
|---|---|---|---|
| tuning | 1367 | 1339 | 28 |
| confirm | 1055 | 1039 | 16 |

kept in the training set: 44 of 2422 unchanged eval lines

| reason bucket | lines |
|---|---|
| A: v1 judged (>= 20 grams), containment < 0.25 ; parts line/gt differ | 7 |
| A: v1 judged (>= 20 grams), containment < 0.25 ; same parts | 7 |
| B: fewer than 20 grams (18) ; same parts | 5 |
| B: fewer than 20 grams (16) ; same parts | 3 |
| B: fewer than 20 grams (15) ; same parts | 3 |
| B: fewer than 20 grams (11) ; parts line/gt differ | 3 |
| B: fewer than 20 grams (19) ; same parts | 2 |
| B: fewer than 20 grams (4) ; same parts | 2 |
| B: fewer than 20 grams (11) ; same parts | 2 |
| B: fewer than 20 grams (19) ; parts line/gt differ | 2 |
| B: fewer than 20 grams (12) ; parts line/gt differ | 2 |
| B: fewer than 20 grams (2) ; same parts | 1 |
| B: fewer than 20 grams (18) ; parts line/gt differ | 1 |
| B: fewer than 20 grams (14) ; same parts | 1 |
| B: fewer than 20 grams (17) ; same parts | 1 |
| B: fewer than 20 grams (12) ; same parts | 1 |
| B: fewer than 20 grams (7) ; same parts | 1 |

first 12 kept lines: page, tier, grams in line, grams of own eval page, shared, parts in line parse, parts in answer parse, bucket
- o0119 | tuning | 16 | 11 | 3 | 2 | 2 | B: fewer than 20 grams (16); v1b result 0.0
- o0121 | tuning | 19 | 16 | 3 | 2 | 2 | B: fewer than 20 grams (19); v1b result 0.0
- o0123 | tuning | 15 | 14 | 1 | 2 | 2 | B: fewer than 20 grams (15); v1b result 0.0
- o0132 | tuning | 16 | 15 | 4 | 2 | 2 | B: fewer than 20 grams (16); v1b result 0.0
- o0136 | tuning | 16 | 16 | 4 | 2 | 2 | B: fewer than 20 grams (16); v1b result 0.0
- o0226 | tuning | 25 | 27 | 0 | 1 | 2 | A: v1 judged (>= 20 grams), containment < 0.25; v1b skips it ; 0 grams shared with its own page
- o0300 | tuning | 2 | 2 | 2 | 2 | 2 | B: fewer than 20 grams (2); v1b result 0.0
- o0316 | tuning | 18 | 12 | 4 | 1 | 2 | B: fewer than 20 grams (18); v1b result 0.0
- o0442 | tuning | 4 | 4 | 4 | 2 | 2 | B: fewer than 20 grams (4); v1b result 0.0
- o0481 | tuning | 42 | 44 | 8 | 2 | 2 | A: v1 judged (>= 20 grams), containment < 0.25; v1b skips it ; 8 of 44 own-page grams shared
- o0494 | tuning | 4 | 4 | 4 | 2 | 2 | B: fewer than 20 grams (4); v1b result 0.0
- o0716 | tuning | 18 | 21 | 8 | 2 | 2 | B: fewer than 20 grams (18); v1b result 0.0

```
controls lines 2422 excluded by a match (v1, v2 or v1b) 2293 dropped only as unjudgeable by v1b 85 kept 44
```

#### Diagnosis of the two planted controls (out/diagnose_control.out, ops/arrangement_probe/diagnose_control.py)

```
== o0226 ekern lines 43
line check v1: ((0.0, None), 25) threshold 0.25, MIN_GRAMS 20
line: melodic lines [31] grams 25
gt musicxml: melodic lines [28, 11] grams 27
eval_grams entry 27 common with line 0 common with gt 27
v2 None | v1b None
best other eval answers by shared grams []
== o2411 ekern lines 42
line check v1: ((0.0, None), 7) threshold 0.25, MIN_GRAMS 20
line: melodic lines [20, 9] grams 7
gt musicxml: melodic lines [20, 15] grams 13
eval_grams entry 13 common with line 4 common with gt 13
v2 None | v1b None
best other eval answers by shared grams [('olimpic-scanned-calib/o2410', 4), ('olimpic-scanned-calib/o2411', 4), ('musicorpus-calib/c078', 3)]
---- detail
o0226 line parts 1 gt parts 2
   line notes 31 intervals [0, 5, 8, -17, 3, 0, 6, -7, 3, 0, 5, -8, 6, 0, 3, -2, 3, -9, 6, 0, 3, -31, 0, 0] stretches(run16,>=4 distinct) 15
   gt notes 28 intervals [0, 5, 8, 0, -14, 0, 6, 8, -12, 0, 5, -2, 0, 3, 6, -8, 0, 3, -3, 0, 3, -3, 0, 4] stretches(run16,>=4 distinct) 12
   gt notes 11 intervals [0, 2, 0, 1, 0, -22, 0, 22, -1, -21] stretches(run16,>=4 distinct) 0
  v1b judge(line) (0.0, None)
o2411 line parts 2 gt parts 2
   line notes 20 intervals [3, 3, 3, -9, 3, 3, 3, -9, 3, 3, 3, -9, 3, 3, 3, -9, 3, 3, 3] stretches(run16,>=4 distinct) 0
   line notes 9 intervals [7, 5, 0, 0, -12, 7, 5, 0] stretches(run16,>=4 distinct) 0
   gt notes 20 intervals [3, 3, 3, -9, 3, 3, 3, -9, 3, 3, 3, -9, 3, 3, 3, -9, 3, 3, 3] stretches(run16,>=4 distinct) 0
   gt notes 15 intervals [7, 5, -12, 0, 7, -7, 7, 5, -12, 0, 7, 5, 0, 0] stretches(run16,>=4 distinct) 0
  v1b judge(line) (0.0, None)

```

#### Table R2-1: every verified version (title search, melody search or both), builder lines and the rule that excluded them

| work | PDMX title | PDMX composer | bars | found by | builder lines | v1 | v2 | v1b match | cannot judge | any match | version caught |
|---|---|---|---|---|---|---|---|---|---|---|---|
| schubert_ave_maria_d839 | Ave Maria | Schubert | 28 | title | 15 | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | title | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_danse_macabre | Danse Macabre | Camille Saint-Saëns | 113 | title+melody | 16 | 4 | 4 | 0 | 0 | 4 | yes |
| saint_saens_danse_macabre | La danse macabre - melodía | Transcripción: Dario R. Hernán | 113 | title+melody | 12 | 2 | 2 | 0 | 0 | 2 | yes |
| schubert_ave_maria_d839 | Ave Maria | Franz SchubertArr. Robert W. H | 65 | title+melody | 14 | 6 | 5 | 4 | 0 | 6 | yes |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | title | 1 | 0 | 0 | 0 | 0 | 0 | NO |
| schubert_ave_maria_d839 | Ave Maria | Franz Schubert | 26 | title | 16 | 4 | 4 | 0 | 0 | 4 | yes |
| brahms_wiegenlied_op49_4 | Wiegenlied Jig | Johannes Brahms (Op.49 No.4 18 | 17 | title | 1 | 0 | 0 | 0 | 0 | 0 | NO |
| haydn_mermaids_song | Now The Dancing Sunbeams Play (The Mermaid's Song) | Joseph Haydn | 129 | title+melody | 7 | 7 | 7 | 0 | 0 | 7 | yes |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | title | 1 | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | LULLABY (Brahms) - Johannes Brahms | NA | 17 | title | 4 | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | title | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | title | 1 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save the King. BF13.096 | NA | 28 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save the King TS.004 | NA | 28 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save America | NA | 28 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save the King | NA | 28 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save the King | NA | 28 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save the King. BF13.096 | NA | 28 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save the King | NA | 28 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God save the King. JWDM.19 | NA | 28 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save the Queen - National Anthem - Solo Violin | NA | 14 | melody | 1 | 1 | 1 | 0 | 0 | 1 | yes |
| saint_saens_god_save_the_king | National Anthem(untitled). WHG.034 | NA | 28 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save the Queen | Unknown | 14 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save the King. BC.02 | NA | 14 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save the King. BC.02 | NA | 14 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | Henry Carey - America - 119 | Henry Carey 1745 | 13 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | GOD SAVE THE KING | NA | 34 | melody | 1 | 1 | 1 | 0 | 0 | 1 | yes |
| saint_saens_god_save_the_king | GOD SAVE THE KING | NA | 34 | melody | 1 | 1 | 1 | 0 | 0 | 1 | yes |
| saint_saens_god_save_the_king | God Save the King. TJD.40 | NA | 18 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save the King JBut.311 | NA | 34 | melody | 0 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | The National Anthem. WHG.031 | NA | 28 | melody | 1 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | National AnthemThe. WHG.031 | NA | 28 | melody | 1 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | The National Anthem. WHG.031 | NA | 28 | melody | 1 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God save the Queen | NA | 28 | melody | 5 | 0 | 0 | 0 | 0 | 0 | NO |
| saint_saens_god_save_the_king | God Save The Queen. WG.01 | NA | 43 | melody | 6 | 2 | 2 | 0 | 0 | 2 | yes |

#### Table R2-2: per eval work

| eval work | found by title: versions | with builder lines | caught | found by melody: versions | with builder lines | caught |
|---|---|---|---|---|---|---|
| schubert_ave_maria_d839 | 3 | 3 | 2 | 1 | 1 | 1 |
| brahms_wiegenlied_op49_4 | 7 | 5 | 0 | 0 | 0 | 0 |
| saint_saens_danse_macabre | 2 | 2 | 2 | 2 | 2 | 2 |
| haydn_mermaids_song | 1 | 1 | 1 | 1 | 1 | 1 |
| saint_saens_god_save_the_king | 0 | 0 | 0 | 23 | 8 | 4 |

caught-title: 3 of 4

caught-melody: 4 of 4

barrier (composer + alias title) would have dropped 13 of the 36 verified versions

versions verified 36 (with builder lines 19), versions with a matched line 9, lines 105, lines matched 28

#### Table R2-3: planted eval lines, rerun (50 OLiMPiC-scanned eval pages)

| group | what was done | lines | v1 | v2 | v1b match | any match | kept in the training set |
|---|---|---|---|---|---|---|---|
| ident | unchanged eval answer (control) | 50 | 48 | 48 | 5 | 48 | 2 |
| p2 | up 2 semitones | 50 | 48 | 48 | 5 | 48 | 2 |
| p7 | up 7 semitones (another key) | 50 | 48 | 48 | 5 | 48 | 2 |
| half | rhythm halved | 50 | 48 | 48 | 5 | 48 | 2 |
| dbl | rhythm doubled | 44 | 43 | 43 | 5 | 43 | 1 |

planted unchanged: 48 of 50
- NOT excluded: planted/ident/o0226 (31 notes)
- NOT excluded: planted/ident/o2411 (53 notes)

#### Barrier (out/barrier.json) and the 15 drops with hand check (out/barrier_sample.tsv; the sample of 30 is the whole set of 15)

```
{
 "pool": 182842,
 "dedup_pool": 42409,
 "B1_composer_and_alias_title": 14,
 "B1_in_dedup": 8,
 "B2_work_keys_fixed_surname": 1,
 "B2_in_dedup": 1,
 "union": 15,
 "union_in_dedup": 9,
 "works_with_a_candidate": 7
}
```

| pool score (tail) | rule | PDMX title | composer | matched eval work | hand check |
|---|---|---|---|---|---|
| RwakLZTk | B1 | Now The Dancing Sunbeams Play (The Mermaid's Song) | Joseph Haydn | olimpic:6472842 | true version |
| ujs4Li1m | B1 | Ave Maria | Franz Schubert | olimpic:6389103 | true version |
| 824fSEPD | B1 | Danse Macabre | Camille Saint-Saëns | collabscore:Camille Saint-Saëns:Danse macabre (Mélodie) | true version |
| jjwwRLqd | B1 | Ave Maria | Schubert | olimpic:6389103 | true version |
| EdFtBjUK | B1 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version |
| M5i1Pzdp | B1 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version |
| hUGMj4PY | B2 | XML Swan Song SerenadeD957No4-dminor 01-11-20 | Franz Schubert(1797 - 1828) |  | FALSE drop (Schwanengesang No.4 Serenade; the eval song is Die Stadt, same set) |
| cUDvGhaL | B1 | La danse macabre - melodía | Transcripción: Dario R. Hernán | collabscore:Camille Saint-Saëns:Danse macabre (Mélodie) | true version |
| q3m6VJVn | B1 | Beethoven Rasumovsky Quartet I:iii Adagio arr. gui | Beethoven | openscore-quartets-camera:String Quartet No.1, Op.18 No.1 | FALSE drop (other quartet: Rasumovsky Op.59 No.1, the eval work is Op.18 No.1) |
| uXDhodBk | B1 | Ave Maria | Franz SchubertArr. Robert W. H | olimpic:6389103 | true version |
| XenZZpD5 | B1 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version |
| 8JPtyPYT | B1 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version |
| fsS7bMra | B1 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version |
| QeSPWDHE | B1 | Wiegenlied Jig | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version |
| f2oUvzLm | B1 | LULLABY (Brahms) - Johannes Brahms | NA | olimpic:5098678 | true version |

#### Melody top 100 with hand verdict (out/melody_top100_evidence.tsv, versions_hand_r2.tsv)

| n | pool score (tail) | eval work | shared 6-grams | shared 8-runs | f (6-grams) | f8 | longest shared interval run | PDMX title | composer | bars | verdict |
|---|---|---|---|---|---|---|---|---|---|---|---|
| 1 | RwakLZTk | olimpic:6472842 | 600 | 601 | 0.68 | 0.632 | 45 | Now The Dancing Sunbeams Play (The Merma | Joseph Haydn | 129 | version: title carries the song name (The Mermaid's Song), Joseph Haydn; melody |
| 2 | 824fSEPD | collabscore:Camille Saint-Saëns:Danse ma | 112 | 105 | 0.531 | 0.439 | 47 | Danse Macabre | Camille Saint-Saëns | 113 | version: title and composer match the alias; same as round 1 hand review; melod |
| 3 | cUDvGhaL | collabscore:Camille Saint-Saëns:Danse ma | 105 | 90 | 0.61 | 0.495 | 47 | La danse macabre - melodía | Transcripción: Dario R | 113 | version: title and composer match the alias; same as round 1 hand review; melod |
| 4 | aaD3din9 | collabscore:Camille Saint-Saëns:God save | 36 | 34 | 1.0 | 1.0 | 41 | God Save the King. BF13.096 | Anonymous | 28 | version: same melody: longest shared interval run 41, key 1 time 3/4; same TUNE |
| 5 | rigxujeq | collabscore:Camille Saint-Saëns:God save | 36 | 34 | 1.0 | 1.0 | 41 | God Save the King TS.004 | Anonymous | 28 | version: same melody: longest shared interval run 41, key 2 time 3/4; same TUNE |
| 6 | hL285u24 | collabscore:Camille Saint-Saëns:God save | 36 | 34 | 1.0 | 1.0 | 41 | God Save America | Misc tunes | 28 | version: same melody: longest shared interval run 41, key 2 time 3/4; same TUNE |
| 7 | xQ35UrPX | collabscore:Camille Saint-Saëns:God save | 36 | 34 | 1.0 | 1.0 | 41 | God Save the King | Anonymous | 28 | version: same melody: longest shared interval run 41, key 2 time 3/4; same TUNE |
| 8 | aEFyMf5P | collabscore:Camille Saint-Saëns:God save | 36 | 34 | 1.0 | 1.0 | 41 | God Save the King | Anonymous | 28 | version: same melody: longest shared interval run 41, key 2 time 3/4; same TUNE |
| 9 | UHHXMtNL | collabscore:Camille Saint-Saëns:God save | 36 | 34 | 1.0 | 1.0 | 41 | God Save the King. BF13.096 | Anonymous | 28 | version: same melody: longest shared interval run 41, key 1 time 3/4; same TUNE |
| 10 | Fvp1Hw33 | collabscore:Camille Saint-Saëns:God save | 36 | 34 | 1.0 | 1.0 | 41 | God Save the King | Anonymous | 28 | version: same melody: longest shared interval run 41, key 1 time 3/4; same TUNE |
| 11 | w2gQxNu9 | collabscore:Camille Saint-Saëns:God save | 37 | 34 | 1.0 | 0.971 | 41 | God save the King. JWDM.19 | Misc tunes | 28 | version: same melody: longest shared interval run 41, key 2 time 3/4; same TUNE |
| 12 | knbANAxj | collabscore:Camille Saint-Saëns:God save | 35 | 33 | 0.897 | 0.892 | 40 | God Save the Queen - National Anthem - S | NA | 14 | version: same melody: longest shared interval run 40, key 0 time 3/4; same TUNE |
| 13 | uDqXTUYM | collabscore:Camille Saint-Saëns:God save | 33 | 31 | 0.892 | 0.886 | 38 | National Anthem(untitled). WHG.034 | Misc tunes | 28 | version: same melody: longest shared interval run 38, key -1 time 3/4; same TUN |
| 14 | XPHdfZ76 | collabscore:Camille Saint-Saëns:God save | 31 | 29 | 0.886 | 0.879 | 36 | God Save the Queen | Unknown | 14 | version: same melody: longest shared interval run 36, key 1 time 3/4; same TUNE |
| 15 | Xu58kfTE | collabscore:Camille Saint-Saëns:God save | 31 | 29 | 0.886 | 0.879 | 36 | God Save the King. BC.02 | Anonymous | 14 | version: same melody: longest shared interval run 36, key 1 time 3/4; same TUNE |
| 16 | nfqU5WCH | collabscore:Camille Saint-Saëns:God save | 31 | 29 | 0.886 | 0.879 | 36 | God Save the King. BC.02 | Anonymous | 14 | version: same melody: longest shared interval run 36, key 1 time 3/4; same TUNE |
| 17 | Xn7a7KyY | collabscore:Camille Saint-Saëns:God save | 31 | 29 | 0.886 | 0.879 | 36 | Henry Carey - America - 119 | Henry Carey 1745 | 13 | version: same melody: longest shared interval run 36, key 2 time 3/4; same TUNE |
| 18 | ihwkoGdp | openscore-quartets-camera:String Quartet | 43 | 37 | 0.597 | 0.446 | 15 | Book1 P3 No.7 | é²æç¹åååæççä¹æ² | 14 | discard: rank 18, run 15: generic scale/exercise/test file matching a quartet w |
| 19 | nb1TqaSb | openscore-quartets-camera:String Quartet | 15 | 16 | 1.0 | 1.0 | 16 | TEST: Q inline | Misc tunes | 3 | discard: rank 19, run 16: generic scale/exercise/test file matching a quartet w |
| 20 | 5a2zzEP3 | openscore-quartets-camera:String Quartet | 15 | 16 | 1.0 | 1.0 | 16 | TEST: Breath mark | Misc tunes | 4 | discard: rank 20, run 16: generic scale/exercise/test file matching a quartet w |
| 21 | 8p1bF6GR | openscore-quartets-camera:String Quartet | 15 | 16 | 1.0 | 1.0 | 16 | TEST: Q inline | Misc tunes | 3 | discard: rank 21, run 16: generic scale/exercise/test file matching a quartet w |
| 22 | bR1rNnrG | openscore-quartets-camera:String Quartet | 15 | 16 | 1.0 | 1.0 | 16 | TEST: Q inline | Misc tunes | 3 | discard: rank 22, run 16: generic scale/exercise/test file matching a quartet w |
| 23 | zyfCVtbU | openscore-quartets-camera:String Quartet | 15 | 16 | 1.0 | 1.0 | 16 | G Major - Sol Groot - Sol Majeur détaché | anneliesmdeco | 25 | discard: rank 23, run 16: generic scale/exercise/test file matching a quartet w |
| 24 | kjiCu3B7 | openscore-quartets-camera:String Quartet | 15 | 16 | 1.0 | 1.0 | 16 | TEST: Breath mark | Misc tunes | 4 | discard: rank 24, run 16: generic scale/exercise/test file matching a quartet w |
| 25 | Tp4CXujD | openscore-quartets-camera:String Quartet | 32 | 31 | 0.604 | 0.508 | 16 | C Mayor scale Piano fingering 1+2 Octave | NA | 3 | discard: rank 25, run 16: generic scale/exercise/test file matching a quartet w |
| 26 | HWyt7BWN | collabscore:Camille Saint-Saëns:God save | 30 | 26 | 0.698 | 0.605 | 24 | GOD SAVE THE KING | Anonymous | 34 | version: same melody: longest shared interval run 24, key 2 time 3/4; same TUNE |
| 27 | Gb82rcnL | collabscore:Camille Saint-Saëns:God save | 30 | 26 | 0.698 | 0.605 | 24 | GOD SAVE THE KING | Anonymous | 34 | version: same melody: longest shared interval run 24, key 2 time 3/4; same TUNE |
| 28 | rcLPdFh2 | openscore-quartets-camera:String Quartet | 19 | 15 | 1.0 | 1.0 | 15 | 2 Octave Scales Chromatic Order | Lessons - Scales | 96 | discard: rank 28, run 15: generic scale/exercise/test file matching a quartet w |
| 29 | eMJHQHw5 | collabscore:Camille Saint-Saëns:God save | 26 | 22 | 0.743 | 0.667 | 22 | God Save the King. TJD.40 | Anonymous | 18 | version: same melody: longest shared interval run 22, key 1 time 3/4; same TUNE |
| 30 | 5cERYZWm | openscore-quartets-camera:String Quartet | 66 | 53 | 0.384 | 0.272 | 17 | Daily Vocal Exercises | Misc | 38 | discard: rank 30, run 17: generic scale/exercise/test file matching a quartet w |
| 31 | Fuiq83x2 | collabscore:Camille Saint-Saëns:God save | 26 | 22 | 0.722 | 0.647 | 26 | God Save the King JBut.311 | Anonymous | 34 | version: same melody: longest shared interval run 26, key 1 time 3/4; same TUNE |
| 32 | mWfQpA9R | collabscore:Camille Saint-Saëns:God save | 30 | 26 | 0.612 | 0.531 | 25 | The National Anthem. WHG.031 | Misc tunes | 28 | version: same melody: longest shared interval run 25, key 2 time 3/4; same TUNE |
| 33 | hYvXbqdi | collabscore:Camille Saint-Saëns:God save | 30 | 26 | 0.612 | 0.531 | 25 | National AnthemThe. WHG.031 | Misc tunes | 28 | version: same melody: longest shared interval run 25, key 2 time 3/4; same TUNE |
| 34 | FaW8pexo | collabscore:Camille Saint-Saëns:God save | 30 | 26 | 0.612 | 0.531 | 25 | The National Anthem. WHG.031 | Misc tunes | 28 | version: same melody: longest shared interval run 25, key 2 time 3/4; same TUNE |
| 35 | S2QBUkA4 | openscore-quartets-camera:String Quartet | 18 | 16 | 1.0 | 0.842 | 16 | D Major Re Groot Ré Majeur Scale Violin  | anneliesmdeco | 27 | discard: rank 35, run 16: generic scale/exercise/test file matching a quartet w |
| 36 | rRD4mBpT | openscore-quartets-camera:String Quartet | 18 | 16 | 1.0 | 0.842 | 16 | G Major - Sol Groot - Sol Majeur Violin  | anneliesmdeco | 27 | discard: rank 36, run 16: generic scale/exercise/test file matching a quartet w |
| 37 | FSX2Nkhq | openscore-quartets-camera:String Quartet | 18 | 16 | 1.0 | 0.842 | 16 | A Major La Groot La Majeur Violin Scale | anneliesmdeco | 27 | discard: rank 37, run 16: generic scale/exercise/test file matching a quartet w |
| 38 | vWBhVSNe | openscore-quartets-camera:String Quartet | 35 | 29 | 0.761 | 0.453 | 15 | Modern Musical Modes | Composer | 28 | discard: rank 38, run 15: generic scale/exercise/test file matching a quartet w |
| 39 | KGbKqBPV | openscore-quartets-camera:String Quartet | 88 | 65 | 0.365 | 0.201 | 14 | Etude N 35 | G. Kopprasch | 55 | discard: rank 39, run 14: generic scale/exercise/test file matching a quartet w |
| 40 | TUGiTehq | openscore-quartets-camera:String Quartet | 31 | 31 | 0.5 | 0.408 | 16 | Warm Up | Daniel Gnawh | 102 | discard: rank 40, run 16: generic scale/exercise/test file matching a quartet w |
| 41 | ihuYnBz6 | openscore-quartets-camera:String Quartet | 23 | 18 | 0.92 | 0.643 | 11 | TEST: Keysig change: D major to D minor. | Misc tunes | 8 | discard: rank 41, run 11: generic scale/exercise/test file matching a quartet w |
| 42 | H81QJPMf | openscore-quartets-camera:String Quartet | 25 | 15 | 0.926 | 0.75 | 47 | Take On Me Ukulele | A-ha | 145 | discard: rank 42, run 47: repeated-note or ostinato run |
| 43 | hhdB4HaM | openscore-quartets-camera:String Quartet | 87 | 56 | 0.424 | 0.198 | 16 | Book1 P20 No.27 | é²æç¹åååæççä¹æ² | 52 | discard: rank 43, run 16: generic scale/exercise/test file matching a quartet w |
| 44 | y7qSgSG6 | openscore-quartets-camera:String Quartet | 39 | 27 | 0.591 | 0.397 | 11 | O Lowly Sacred Stable - A. Styler Hought | A. Styler Houghton | 16 | discard: rank 44, run 11: generic scale/exercise/test file matching a quartet w |
| 45 | H1R46zBk | openscore-quartets-camera:String Quartet | 21 | 16 | 0.808 | 0.667 | 16 | Exercício para aquecimento | NA | 25 | discard: rank 45, run 16: generic scale/exercise/test file matching a quartet w |
| 46 | JDoG6VJ2 | openscore-quartets-camera:String Quartet | 116 | 84 | 0.208 | 0.124 | 25 | Marcel Moyse 100 etudes faciles et progr | Marcel MOYSE | 79 | discard: rank 46, run 25: generic scale/exercise/test file matching a quartet w |
| 47 | 46T9C8fh | openscore-quartets-camera:String Quartet | 30 | 20 | 0.909 | 0.513 | 17 | 7/8 Octaves Scale and Green Scales in C | Zac | 13 | discard: rank 47, run 17: generic scale/exercise/test file matching a quartet w |
| 48 | 7qbmbqZk | openscore-quartets-camera:String Quartet | 33 | 30 | 0.402 | 0.341 | 13 | HAMILTON SETT (tune 3) | Misc tunes | 36 | discard: rank 48, run 13: generic scale/exercise/test file matching a quartet w |
| 49 | TsGU2Sv2 | openscore-quartets-camera:String Quartet | 26 | 21 | 0.634 | 0.467 | 14 | 'Circle Of Fourths' | ---- | 160 | discard: rank 49, run 14: generic scale/exercise/test file matching a quartet w |
| 50 | WWPTnDuN | openscore-quartets-camera:String Quartet | 50 | 37 | 0.407 | 0.262 | 13 | J. S. Bach Cello Suite 3 (BWV 1009) Bour | J. S. Bach | 52 | discard: rank 50, run 13: generic scale/exercise/test file matching a quartet w |
| 51 | XYziy8X9 | openscore-quartets-camera:String Quartet | 18 | 12 | 0.947 | 0.8 | 11 | Estudo de Articulação - Sax Alto | Souza2016 | 45 | discard: rank 51, run 11: generic scale/exercise/test file matching a quartet w |
| 52 | cTeQLhsS | openscore-quartets-camera:String Quartet | 18 | 12 | 0.947 | 0.8 | 11 | Estudo de Articulação - Flauta Transvers | Souza2016 | 45 | discard: rank 52, run 11: generic scale/exercise/test file matching a quartet w |
| 53 | MdQyyKpF | collabscore:Camille Saint-Saëns:God save | 33 | 29 | 0.351 | 0.312 | 36 | God save the Queen | NA | 28 | version: same melody: longest shared interval run 36, key -3 time 3/4; same TUN |
| 54 | kUqhWX7x | openscore-quartets-camera:String Quartet | 21 | 16 | 0.808 | 0.552 | 16 | TEST: Keysig: D to Dmin in middle of 3 l | Misc tunes | 6 | discard: rank 54, run 16: generic scale/exercise/test file matching a quartet w |
| 55 | M5F2dHxK | olimpic:6472842 | 27 | 23 | 0.45 | 0.371 | 29 | Dance. Roose.0894 A | Misc tunes | 40 | discard: rank 55, run 29: scale-like run, not the same piece |
| 56 | 2UYk83Nz | openscore-quartets-camera:String Quartet | 26 | 25 | 0.426 | 0.329 | 16 | Bb Cornet/Trumpet Scales and Arpeggios - | Paul Cooper | 360 | discard: rank 56, run 16: generic scale/exercise/test file matching a quartet w |
| 57 | pAmroweb | openscore-quartets-camera:String Quartet | 26 | 25 | 0.426 | 0.329 | 16 | Bb Cornet/Trumpet Scales and Arpeggios | Paul Cooper | 360 | discard: rank 57, run 16: generic scale/exercise/test file matching a quartet w |
| 58 | 3c7deL3w | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Notes in header and music | Misc tunes | 2 | discard: rank 58, run 15: generic scale/exercise/test file matching a quartet w |
| 59 | igWSW12Q | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | Simple scale | Unknown | 4 | discard: rank 59, run 15: generic scale/exercise/test file matching a quartet w |
| 60 | JXqvfDSj | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Repeats with initial :: | Misc tunes | 4 | discard: rank 60, run 15: generic scale/exercise/test file matching a quartet w |
| 61 | yS8HqrQE | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Repeat two + three times | Misc tunes | 8 | discard: rank 61, run 15: generic scale/exercise/test file matching a quartet w |
| 62 | ZQ2p78Yb | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Continued line with words | Misc tunes | 2 | discard: rank 62, run 15: generic scale/exercise/test file matching a quartet w |
| 63 | AgP1CYCm | openscore-quartets-camera:String Quartet | 8 | 8 | 1.0 | 1.0 | 16 | Test of w: words. | Misc tunes | 6 | discard: rank 63, run 16: generic scale/exercise/test file matching a quartet w |
| 64 | RbB94g4S | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Repeats with :]: | Misc tunes | 4 | discard: rank 64, run 15: generic scale/exercise/test file matching a quartet w |
| 65 | JzgAMRNT | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Q:slow | Misc tunes | 2 | discard: rank 65, run 15: generic scale/exercise/test file matching a quartet w |
| 66 | L3dZNQdq | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Continued line | Misc tunes | 2 | discard: rank 66, run 15: generic scale/exercise/test file matching a quartet w |
| 67 | p7NxzsP1 | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Repeat two + three times | Misc tunes | 8 | discard: rank 67, run 15: generic scale/exercise/test file matching a quartet w |
| 68 | qcsDnncw | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | F - ionisch | Misc tunes | 2 | discard: rank 68, run 15: generic scale/exercise/test file matching a quartet w |
| 69 | WmHYqtQt | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | Bbmaj7 - ionisch | Misc tunes | 2 | discard: rank 69, run 15: generic scale/exercise/test file matching a quartet w |
| 70 | 3qHyJMb8 | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Notes in header and music | Misc tunes | 2 | discard: rank 70, run 15: generic scale/exercise/test file matching a quartet w |
| 71 | 9UNyJW9g | openscore-quartets-camera:String Quartet | 8 | 8 | 1.0 | 1.0 | 16 | All decorations | Misc tunes | 6 | discard: rank 71, run 16: generic scale/exercise/test file matching a quartet w |
| 72 | iUmedcvg | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Repeats with :: | Misc tunes | 4 | discard: rank 72, run 15: generic scale/exercise/test file matching a quartet w |
| 73 | viSwyPbe | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Repeats with :: | Misc tunes | 4 | discard: rank 73, run 15: generic scale/exercise/test file matching a quartet w |
| 74 | wzAZ8FMw | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: K:none | Misc tunes | 4 | discard: rank 74, run 15: generic scale/exercise/test file matching a quartet w |
| 75 | ZdSX7Pv3 | openscore-quartets-camera:String Quartet | 8 | 8 | 1.0 | 1.0 | 16 | Sample tune - abcm2ps (sample2.abc) - Al | Misc tunes | 6 | discard: rank 75, run 16: generic scale/exercise/test file matching a quartet w |
| 76 | Cv58JPx7 | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 8 | TEST: Keysig: D to Dmin in one line. | Misc tunes | 2 | discard: rank 76, run 8: generic scale/exercise/test file matching a quartet wo |
| 77 | FziFuMgJ | openscore-quartets-camera:String Quartet | 14 | 8 | 1.0 | 1.0 | 15 | Scale of A Major. HS.25 | Misc tunes | 2 | discard: rank 77, run 15: generic scale/exercise/test file matching a quartet w |
| 78 | c8BLqABp | openscore-quartets-camera:String Quartet | 8 | 8 | 1.0 | 1.0 | 16 | Test of w: words. | Misc tunes | 6 | discard: rank 78, run 16: generic scale/exercise/test file matching a quartet w |
| 79 | ouH6bsnX | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Key signature: G (1 sharp) | Misc tunes | 2 | discard: rank 79, run 15: generic scale/exercise/test file matching a quartet w |
| 80 | KXmaYZ96 | openscore-quartets-camera:String Quartet | 8 | 8 | 1.0 | 1.0 | 16 | Clef Changes Within Tune | Misc tunes | 4 | discard: rank 80, run 16: generic scale/exercise/test file matching a quartet w |
| 81 | UWKd8vgt | openscore-quartets-camera:String Quartet | 14 | 8 | 1.0 | 1.0 | 15 | Scale for D Major. HS.14 | Misc tunes | 2 | discard: rank 81, run 15: generic scale/exercise/test file matching a quartet w |
| 82 | 8UAweick | openscore-quartets-camera:String Quartet | 8 | 8 | 1.0 | 1.0 | 15 | Repeat two + three times | Misc tunes | 8 | discard: rank 82, run 15: generic scale/exercise/test file matching a quartet w |
| 83 | SgQgfTZ5 | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | TEST: Continued line with words | Misc tunes | 2 | discard: rank 83, run 15: generic scale/exercise/test file matching a quartet w |
| 84 | 96X1RSX6 | openscore-quartets-camera:String Quartet | 14 | 8 | 1.0 | 1.0 | 15 | Scale of G Major. HS.21 | Misc tunes | 7 | discard: rank 84, run 15: generic scale/exercise/test file matching a quartet w |
| 85 | Me9rp5X2 | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | Bbmaj7 - ionisch | Misc tunes | 2 | discard: rank 85, run 15: generic scale/exercise/test file matching a quartet w |
| 86 | ZGEymTf5 | openscore-quartets-camera:String Quartet | 9 | 8 | 1.0 | 1.0 | 15 | Simple scale | Unknown | 4 | discard: rank 86, run 15: generic scale/exercise/test file matching a quartet w |
| 87 | QTTBGwzu | openscore-quartets-camera:String Quartet | 89 | 42 | 0.426 | 0.19 | 60 | Christmas Medley SOPRANO | Reymond Navio Lovendin | 140 | discard: rank 87, run 60: repeated-note or ostinato run |
| 88 | uXDhodBk | olimpic:6389103 | 68 | 65 | 0.132 | 0.122 | 48 | Ave Maria | Franz SchubertArr. Rob | 65 | version: title and composer match the alias; same as round 1 hand review; melod |
| 89 | aqXzziCY | openscore-quartets-camera:String Quartet | 41 | 26 | 0.494 | 0.299 | 14 | Tenor Sax Major Scales | Lessons - Scales | 34 | discard: rank 89, run 14: generic scale/exercise/test file matching a quartet w |
| 90 | q4gXBfCH | openscore-quartets-camera:String Quartet | 12 | 11 | 0.857 | 0.688 | 16 | TEST Voice change Flute to Piccolo | Misc tunes | 4 | discard: rank 90, run 16: generic scale/exercise/test file matching a quartet w |
| 91 | exv2P1QL | openscore-quartets-camera:String Quartet | 12 | 11 | 0.857 | 0.688 | 16 | TEST Voice change Flute to Piccolo | Misc tunes | 5 | discard: rank 91, run 16: generic scale/exercise/test file matching a quartet w |
| 92 | BtBXd7tE | openscore-quartets-camera:String Quartet | 22 | 15 | 0.733 | 0.5 | 16 | Speed and Coordination Exercise | Kristi Roller | 60 | discard: rank 92, run 16: generic scale/exercise/test file matching a quartet w |
| 93 | c94twL5P | openscore-quartets-camera:String Quartet | 42 | 29 | 0.424 | 0.252 | 15 | il conte rup pum pum pum pum pu | roberta66 | 133 | discard: rank 93, run 15: generic scale/exercise/test file matching a quartet w |
| 94 | L7LyZPqU | openscore-quartets-camera:String Quartet | 24 | 21 | 0.48 | 0.344 | 15 | Piano Scales | Zwe Hlaing Bwa | 28 | discard: rank 94, run 15: generic scale/exercise/test file matching a quartet w |
| 95 | ymFbcSMu | collabscore:Camille Saint-Saëns:God save | 33 | 31 | 0.252 | 0.231 | 38 | God Save The Queen. WG.01 | Misc Traditional | 43 | version: same melody: longest shared interval run 38, key 1 time 4/4; same TUNE |
| 96 | DNfpANy3 | openscore-quartets-camera:String Quartet | 26 | 15 | 0.703 | 0.469 | 13 | Escalas violin 1 J. M. Rubia | J. M. Rubia | 75 | discard: rank 96, run 13: generic scale/exercise/test file matching a quartet w |
| 97 | tr2Vk7jy | openscore-quartets-camera:String Quartet | 33 | 20 | 0.6 | 0.351 | 11 | ØÙØ ØÙØ ÙØ¹ØÙÙ ØÙ ÙÙÙÙ ØÙ - Fawwaz Omeis | Fawwaz Omeish ÙÙØØ² Ø¹ | 17 | discard: rank 97, run 11: generic scale/exercise/test file matching a quartet w |
| 98 | houYMFVR | openscore-quartets-camera:String Quartet | 31 | 19 | 0.62 | 0.365 | 15 | The Fiery Clockface | Misc tunes | 32 | discard: rank 98, run 15: generic scale/exercise/test file matching a quartet w |
| 99 | PPwhLTtE | openscore-quartets-camera:String Quartet | 38 | 22 | 0.585 | 0.314 | 13 | We'll banish Sorrow | Misc tunes | 32 | discard: rank 99, run 13: generic scale/exercise/test file matching a quartet w |
| 100 | H3SyPqFh | openscore-quartets-camera:String Quartet | 38 | 22 | 0.585 | 0.314 | 13 | We'll banish Sorrow | Misc tunes | 32 | discard: rank 100, run 13: generic scale/exercise/test file matching a quartet  |

#### Title search candidates with the fixed search (out/candidates2.tsv): 15 rows, listed in Table R2-1 where verified.

### Evidence tables for re-judging the hand verdicts (generated by ops/arrangement_probe/evidence_tables.py, pasted from out/evidence_tables.md)

Where the hand-verdict files live: `ops/arrangement_probe/out/versions_hand_r2.tsv` (verdict and reason per verified or discarded version, round 2), `out/versions_hand.tsv` (round 1), `out/candidates2.tsv` (title search rows), `out/melody_top100_evidence.tsv` and `out/melody_top100.tsv` (melody top 100 with longest shared interval run, key, time), `out/barrier_sample.tsv` (the 15 drops), `out/raw/mxl/...` (extracted MusicXML of every verified score; the originals are members of data/raw/zenodo.org/15571083@r4/mxl.tar.gz under the same path), eval answers in data/eval/<set>/gt/ and data/calibration/olimpic-scanned-calib/gt/.

#### (a) 13 title-found versions (verdict 'version' where the title search found the score)

| eval work | pool score (path in mxl.tar.gz) | PDMX title | PDMX composer | bars | key, time | hand verdict and why | evidence files |
|---|---|---|---|---|---|---|---|

| olimpic:6389103 | `mxl/10/42/QmSsP2AJGBE7X3RQKPjPEqAQNVMwGWtFCckBUNjjwwRLqd.mxl` | Ave Maria | Schubert | 28 | -2 sharps, 4/4 | version: title and composer match the alias; same as round 1 hand review | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/10/42/QmSsP2AJGBE7X3RQKPjPEqAQNVMwGWtFCckBUNjjwwRLqd.mxl |
| openscore-lieder-camera:Fünf Lieder, Op.49 | `mxl/10/47/QmSUpUn6pUms7Wxegb4vVUDeAbjCzrfraWNf47M5i1Pzdp.mxl` | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | -3 sharps, 3/4 | version: title and composer match the alias; same as round 1 hand review | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/10/47/QmSUpUn6pUms7Wxegb4vVUDeAbjCzrfraWNf47M5i1Pzdp.mxl |
| collabscore:Camille Saint-Saëns:Danse macabre (Mélodie) | `mxl/12/40/QmUrhREDpE8cGNCdpz6PvKa3cJCgGBrSmDQzE1824fSEPD.mxl` | Danse Macabre | Camille Saint-Saëns | 113 | -2 sharps, 3/4 | version: title and composer match the alias; same as round 1 hand review; melody run 47 | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/12/40/QmUrhREDpE8cGNCdpz6PvKa3cJCgGBrSmDQzE1824fSEPD.mxl |
| collabscore:Camille Saint-Saëns:Danse macabre (Mélodie) | `mxl/12/5/QmU6iGJJMgakeZVwLQh3kGKNAYi5pfR2LFQF5zcUDvGhaL.mxl` | La danse macabre - melodía | Transcripción: Dario R. Hernán | 113 | -2 sharps, 3/4 | version: title and composer match the alias; same as round 1 hand review; melody run 47 | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/12/5/QmU6iGJJMgakeZVwLQh3kGKNAYi5pfR2LFQF5zcUDvGhaL.mxl |
| olimpic:6389103 | `mxl/13/14/QmVCq9vkLWJBG96TmSRNyBCBcZmTFA6fi3QqT4uXDhodBk.mxl` | Ave Maria | Franz SchubertArr. Robert W. H | 65 | -2 sharps, 6/8 | version: title and composer match the alias; same as round 1 hand review; melody run 48 | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/13/14/QmVCq9vkLWJBG96TmSRNyBCBcZmTFA6fi3QqT4uXDhodBk.mxl |
| openscore-lieder-camera:Fünf Lieder, Op.49 | `mxl/14/25/QmWikheENT9orh2M7RRhv4aMyAQxKcodkqVj2ufsS7bMra.mxl` | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | 1 sharps, 3/4 | version: title and composer match the alias; same as round 1 hand review | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/14/25/QmWikheENT9orh2M7RRhv4aMyAQxKcodkqVj2ufsS7bMra.mxl |
| olimpic:6389103 | `mxl/14/28/QmWkvjEfXH43QWggnHznD6w7mDmBCuj8FeVmrnujs4Li1m.mxl` | Ave Maria | Franz Schubert | 26 | -2 sharps, 4/4 | version: title and composer match the alias; same as round 1 hand review | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/14/28/QmWkvjEfXH43QWggnHznD6w7mDmBCuj8FeVmrnujs4Li1m.mxl |
| openscore-lieder-camera:Fünf Lieder, Op.49 | `mxl/14/36/QmWp8kGykQqu57Vtv4Sx2kk97Faia6w7FDjNhUQeSPWDHE.mxl` | Wiegenlied Jig | Johannes Brahms (Op.49 No.4 18 | 17 | 1 sharps, 6/8 | version: title and composer match the alias; same as round 1 hand review | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/14/36/QmWp8kGykQqu57Vtv4Sx2kk97Faia6w7FDjNhUQeSPWDHE.mxl |
| olimpic:6472842 | `mxl/15/41/QmXRJ2ajqwHJCDHUn6YrCh6A1TqXmCPQR75euARwakLZTk.mxl` | Now The Dancing Sunbeams Play (The Mermaid's Song) | Joseph Haydn | 129 | 0 sharps, 2/4 | version: title carries the song name (The Mermaid's Song), Joseph Haydn; melody run 45 | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/15/41/QmXRJ2ajqwHJCDHUn6YrCh6A1TqXmCPQR75euARwakLZTk.mxl |
| openscore-lieder-camera:Fünf Lieder, Op.49 | `mxl/6/32/QmNMvW1d69hn3ErrPZezRFkZKn2EEYks6ZJAm3EdFtBjUK.mxl` | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | 1 sharps, 3/4 | version: title and composer match the alias; same as round 1 hand review | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/6/32/QmNMvW1d69hn3ErrPZezRFkZKn2EEYks6ZJAm3EdFtBjUK.mxl |
| olimpic:5098678 | `mxl/7/20/QmPFQZeVnLpVk8bmcBaBuM6goEzx9RTSXhHUzbf2oUvzLm.mxl` | LULLABY (Brahms) - Johannes Brahms | NA | 17 | -5 sharps, 3/4 | version: title and composer match the alias; same as round 1 hand review | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/7/20/QmPFQZeVnLpVk8bmcBaBuM6goEzx9RTSXhHUzbf2oUvzLm.mxl |
| openscore-lieder-camera:Fünf Lieder, Op.49 | `mxl/7/34/QmPNDphJzmNpSi63aWLL71Qu7VerxNCahXwKdb8JPtyPYT.mxl` | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | -3 sharps, 3/4 | version: title and composer match the alias; same as round 1 hand review | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/7/34/QmPNDphJzmNpSi63aWLL71Qu7VerxNCahXwKdb8JPtyPYT.mxl |
| openscore-lieder-camera:Fünf Lieder, Op.49 | `mxl/9/38/QmRq9gnf3wgJYk8L5VuzkXxCD6RGQxJKVDiknjXenZZpD5.mxl` | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | -1 sharps, 3/4 | version: title and composer match the alias; same as round 1 hand review | out/versions_hand_r2.tsv, out/candidates2.tsv, score copy out/raw/mxl/9/38/QmRq9gnf3wgJYk8L5VuzkXxCD6RGQxJKVDiknjXenZZpD5.mxl |

13 rows. The title search also returned one false match, discarded: `mxl/4/34/QmeNbCM8jt7Tt7jVNuyaWcZwZFFwP7uQTP8DFHq3m6VJVn.mxl` Beethoven Rasumovsky Quartet I:iii Adagio arr. gui (Rasumovsky Op.59 No.1 Adagio arr. guitar: other quartet).


#### (b) 27 melody-found versions (23 are the God Save the King tune copies, marked GSK; the 4 others are also in table (a))

| eval work | pool score (path in mxl.tar.gz) | PDMX title | PDMX composer | bars | key, time | hand verdict and why | evidence files (longest shared interval run is in the verdict text) |
|---|---|---|---|---|---|---|---|

| collabscore:Camille Saint-Saëns:Danse macabre (Poème symphonique) | `mxl/12/40/QmUrhREDpE8cGNCdpz6PvKa3cJCgGBrSmDQzE1824fSEPD.mxl` | Danse Macabre | Camille Saint-Saëns | 113 | -2 sharps, 3/4 | version: title and composer match the alias; same as round 1 hand review; melody run 47 | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 2), out/melody_hits.tsv, score copy out/raw/mxl/12/40/QmUrhREDpE8cGNCdpz6PvKa3cJCgGBrSmDQzE1824fSEPD.mxl |
| collabscore:Camille Saint-Saëns:Danse macabre (Poème symphonique) | `mxl/12/5/QmU6iGJJMgakeZVwLQh3kGKNAYi5pfR2LFQF5zcUDvGhaL.mxl` | La danse macabre - melodía | Transcripción: Dario R. Hernán | 113 | -2 sharps, 3/4 | version: title and composer match the alias; same as round 1 hand review; melody run 47 | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 3), out/melody_hits.tsv, score copy out/raw/mxl/12/5/QmU6iGJJMgakeZVwLQh3kGKNAYi5pfR2LFQF5zcUDvGhaL.mxl |
| olimpic:6389103 | `mxl/13/14/QmVCq9vkLWJBG96TmSRNyBCBcZmTFA6fi3QqT4uXDhodBk.mxl` | Ave Maria | Franz SchubertArr. Robert W. H | 65 | -2 sharps, 6/8 | version: title and composer match the alias; same as round 1 hand review; melody run 48 | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 88), out/melody_hits.tsv, score copy out/raw/mxl/13/14/QmVCq9vkLWJBG96TmSRNyBCBcZmTFA6fi3QqT4uXDhodBk.mxl |
| olimpic:6472842 | `mxl/15/41/QmXRJ2ajqwHJCDHUn6YrCh6A1TqXmCPQR75euARwakLZTk.mxl` | Now The Dancing Sunbeams Play (The Mermaid's Song) | Joseph Haydn | 129 | 0 sharps, 2/4 | version: title carries the song name (The Mermaid's Song), Joseph Haydn; melody run 45 | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 1), out/melody_hits.tsv, score copy out/raw/mxl/15/41/QmXRJ2ajqwHJCDHUn6YrCh6A1TqXmCPQR75euARwakLZTk.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/7/56/QmPzetiFNaBBsM7kv1GqxCEuTCK3V9P1R5jgx1aaD3din9.mxl` | God Save the King. BF13.096 | NA | 28 | 1 sharps, 3/4 | version: same melody: longest shared interval run 41, key 1 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 4), out/melody_hits.tsv, score copy out/raw/mxl/7/56/QmPzetiFNaBBsM7kv1GqxCEuTCK3V9P1R5jgx1aaD3din9.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/14/44/QmWtnRMMagDgdtmsuUC2u2EEK4U7QcPEsNV1wjrigxujeq.mxl` | God Save the King TS.004 | NA | 28 | 2 sharps, 3/4 | version: same melody: longest shared interval run 41, key 2 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 5), out/melody_hits.tsv, score copy out/raw/mxl/14/44/QmWtnRMMagDgdtmsuUC2u2EEK4U7QcPEsNV1wjrigxujeq.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/1/55/QmbYzZwUpARDhTdVaXMNzn1Ue9CwiEwE9wMJ67hL285u24.mxl` | God Save America | NA | 28 | 2 sharps, 3/4 | version: same melody: longest shared interval run 41, key 2 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 6), out/melody_hits.tsv, score copy out/raw/mxl/1/55/QmbYzZwUpARDhTdVaXMNzn1Ue9CwiEwE9wMJ67hL285u24.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/10/50/QmSweyTELhpKRKPY4wQtAArLBJDc6MfY4R7w2txQ35UrPX.mxl` | God Save the King | NA | 28 | 2 sharps, 3/4 | version: same melody: longest shared interval run 41, key 2 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 7), out/melody_hits.tsv, score copy out/raw/mxl/10/50/QmSweyTELhpKRKPY4wQtAArLBJDc6MfY4R7w2txQ35UrPX.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/5/24/QmfH3DRa8twTX9PB7bp9NzDwyG3GCekzr55v5oaEFyMf5P.mxl` | God Save the King | NA | 28 | 2 sharps, 3/4 | version: same melody: longest shared interval run 41, key 2 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 8), out/melody_hits.tsv, score copy out/raw/mxl/5/24/QmfH3DRa8twTX9PB7bp9NzDwyG3GCekzr55v5oaEFyMf5P.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/3/1/Qmd2TsGufhBwVsnVfM561Ka65bqsjKu8LavVy6UHHXMtNL.mxl` | God Save the King. BF13.096 | NA | 28 | 1 sharps, 3/4 | version: same melody: longest shared interval run 41, key 1 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 9), out/melody_hits.tsv, score copy out/raw/mxl/3/1/Qmd2TsGufhBwVsnVfM561Ka65bqsjKu8LavVy6UHHXMtNL.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/3/43/QmdSeNbEvcKtBxqP56B4Dqhd3xzuSoAjmSdtkhFvp1Hw33.mxl` | God Save the King | NA | 28 | 1 sharps, 3/4 | version: same melody: longest shared interval run 41, key 1 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 10), out/melody_hits.tsv, score copy out/raw/mxl/3/43/QmdSeNbEvcKtBxqP56B4Dqhd3xzuSoAjmSdtkhFvp1Hw33.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/15/45/QmXTtmie66DoSApDYETiEjfpJCU7WHJUBAgZg5w2gQxNu9.mxl` | God save the King. JWDM.19 | NA | 28 | 2 sharps, 3/4 | version: same melody: longest shared interval run 41, key 2 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 11), out/melody_hits.tsv, score copy out/raw/mxl/15/45/QmXTtmie66DoSApDYETiEjfpJCU7WHJUBAgZg5w2gQxNu9.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/16/10/QmYAqMixbCAFmKcpcNm1Vew8PW99EB95JMBBb5knbANAxj.mxl` | God Save the Queen - National Anthem - Solo Violin | NA | 14 | 0 sharps, 3/4 | version: same melody: longest shared interval run 40, key 0 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 12), out/melody_hits.tsv, score copy out/raw/mxl/16/10/QmYAqMixbCAFmKcpcNm1Vew8PW99EB95JMBBb5knbANAxj.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/17/20/QmZFwxHiHVk9hxVkcyu3kBUnhR51krTP66ygJPuDqXTUYM.mxl` | National Anthem(untitled). WHG.034 | NA | 28 | -1 sharps, 3/4 | version: same melody: longest shared interval run 38, key -1 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 13), out/melody_hits.tsv, score copy out/raw/mxl/17/20/QmZFwxHiHVk9hxVkcyu3kBUnhR51krTP66ygJPuDqXTUYM.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/17/18/QmZEqUaFGWYmpLUwee8qxfBETTD9mHAT2XTDceXPHdfZ76.mxl` | God Save the Queen | Unknown | 14 | 1 sharps, 3/4 | version: same melody: longest shared interval run 36, key 1 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 14), out/melody_hits.tsv, score copy out/raw/mxl/17/18/QmZEqUaFGWYmpLUwee8qxfBETTD9mHAT2XTDceXPHdfZ76.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/4/44/QmetySURVuegKzyoDBJYqZ5V8qiSfCuwxcq9LoXu58kfTE.mxl` | God Save the King. BC.02 | NA | 14 | 1 sharps, 3/4 | version: same melody: longest shared interval run 36, key 1 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 15), out/melody_hits.tsv, score copy out/raw/mxl/4/44/QmetySURVuegKzyoDBJYqZ5V8qiSfCuwxcq9LoXu58kfTE.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/0/28/Qmakj5cy25Z5Q3eg7ai3xCY1ZNthZauCbaBh6RnfqU5WCH.mxl` | God Save the King. BC.02 | NA | 14 | 1 sharps, 3/4 | version: same melody: longest shared interval run 36, key 1 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 16), out/melody_hits.tsv, score copy out/raw/mxl/0/28/Qmakj5cy25Z5Q3eg7ai3xCY1ZNthZauCbaBh6RnfqU5WCH.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/5/12/QmfBmcLj9mNWdL9RyCdm1v8twZV2y4Lm4NWwKoXn7a7KyY.mxl` | Henry Carey - America - 119 | Henry Carey 1745 | 13 | 2 sharps, 3/4 | version: same melody: longest shared interval run 36, key 2 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 17), out/melody_hits.tsv, score copy out/raw/mxl/5/12/QmfBmcLj9mNWdL9RyCdm1v8twZV2y4Lm4NWwKoXn7a7KyY.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/1/11/QmbbYRhJ3Kdpty8yYNCDSbbMJDY3RZQPko9QztHWyt7BWN.mxl` | GOD SAVE THE KING | NA | 34 | 2 sharps, 3/4 | version: same melody: longest shared interval run 24, key 2 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 26), out/melody_hits.tsv, score copy out/raw/mxl/1/11/QmbbYRhJ3Kdpty8yYNCDSbbMJDY3RZQPko9QztHWyt7BWN.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/16/53/QmYXYTU4uYFqBB8e8mCb6pWY61JJVTr76UpzhxGb82rcnL.mxl` | GOD SAVE THE KING | NA | 34 | 2 sharps, 3/4 | version: same melody: longest shared interval run 24, key 2 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 27), out/melody_hits.tsv, score copy out/raw/mxl/16/53/QmYXYTU4uYFqBB8e8mCb6pWY61JJVTr76UpzhxGb82rcnL.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/8/42/QmQsSz4z88Y794GNFJhv83tKCAdPXMFhkYehwPeMJHQHw5.mxl` | God Save the King. TJD.40 | NA | 18 | 1 sharps, 3/4 | version: same melody: longest shared interval run 22, key 1 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 29), out/melody_hits.tsv, score copy out/raw/mxl/8/42/QmQsSz4z88Y794GNFJhv83tKCAdPXMFhkYehwPeMJHQHw5.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/4/38/Qmeq1aCBn8ctUVqKsxAEZA1oZ8QQy9mCTKh8svFuiq83x2.mxl` | God Save the King JBut.311 | NA | 34 | 1 sharps, 3/4 | version: same melody: longest shared interval run 26, key 1 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 31), out/melody_hits.tsv, score copy out/raw/mxl/4/38/Qmeq1aCBn8ctUVqKsxAEZA1oZ8QQy9mCTKh8svFuiq83x2.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/7/16/QmPDxE6NjjeYDPjcurN2N77dVjAkK6EKaCWapgmWfQpA9R.mxl` | The National Anthem. WHG.031 | NA | 28 | 2 sharps, 3/4 | version: same melody: longest shared interval run 25, key 2 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 32), out/melody_hits.tsv, score copy out/raw/mxl/7/16/QmPDxE6NjjeYDPjcurN2N77dVjAkK6EKaCWapgmWfQpA9R.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/14/44/QmWtfo62QKSFLP5qFY757uen4TDxUJvWg4CctMhYvXbqdi.mxl` | National AnthemThe. WHG.031 | NA | 28 | 2 sharps, 3/4 | version: same melody: longest shared interval run 25, key 2 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 33), out/melody_hits.tsv, score copy out/raw/mxl/14/44/QmWtfo62QKSFLP5qFY757uen4TDxUJvWg4CctMhYvXbqdi.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/1/42/Qmbss8TCMWoJp8ZbozKDqicE6HDcJ7hSqFNvgSFaW8pexo.mxl` | The National Anthem. WHG.031 | NA | 28 | 2 sharps, 3/4 | version: same melody: longest shared interval run 25, key 2 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 34), out/melody_hits.tsv, score copy out/raw/mxl/1/42/Qmbss8TCMWoJp8ZbozKDqicE6HDcJ7hSqFNvgSFaW8pexo.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/9/44/QmRtyfXUn23xwHZyXxz8usfbw3WTqnokGskRUJMdQyyKpF.mxl` | God save the Queen | NA | 28 | -3 sharps, 3/4 | version: same melody: longest shared interval run 36, key -3 time 3/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 53), out/melody_hits.tsv, score copy out/raw/mxl/9/44/QmRtyfXUn23xwHZyXxz8usfbw3WTqnokGskRUJMdQyyKpF.mxl |
| GSK collabscore:Camille Saint-Saëns:God save the King | `mxl/14/25/QmWiSguiSRbHieBkmhBQhyowm61QAf3Ho1KJMMymFbcSMu.mxl` | God Save The Queen. WG.01 | NA | 43 | 1 sharps, 4/4 | version: same melody: longest shared interval run 38, key 1 time 4/4; same TUNE as the eval setting (God Save the King), other arrangement | out/versions_hand_r2.tsv, out/melody_top100_evidence.tsv (rank 95), out/melody_hits.tsv, score copy out/raw/mxl/14/25/QmWiSguiSRbHieBkmhBQhyowm61QAf3Ho1KJMMymFbcSMu.mxl |

27 rows, 23 GSK.


#### (c) 15 barrier drops

| pool score (path in mxl.tar.gz) | rule | PDMX title | composer | matched eval work | hand check | evidence files |
|---|---|---|---|---|---|---|

| `mxl/15/41/QmXRJ2ajqwHJCDHUn6YrCh6A1TqXmCPQR75euARwakLZTk.mxl` | B1 | Now The Dancing Sunbeams Play (The Mermaid's Song) | Joseph Haydn | olimpic:6472842 | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/14/28/QmWkvjEfXH43QWggnHznD6w7mDmBCuj8FeVmrnujs4Li1m.mxl` | B1 | Ave Maria | Franz Schubert | olimpic:6389103 | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/12/40/QmUrhREDpE8cGNCdpz6PvKa3cJCgGBrSmDQzE1824fSEPD.mxl` | B1 | Danse Macabre | Camille Saint-Saëns | collabscore:Camille Saint-Saëns:Danse macabre (Mélodie) | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/10/42/QmSsP2AJGBE7X3RQKPjPEqAQNVMwGWtFCckBUNjjwwRLqd.mxl` | B1 | Ave Maria | Schubert | olimpic:6389103 | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/6/32/QmNMvW1d69hn3ErrPZezRFkZKn2EEYks6ZJAm3EdFtBjUK.mxl` | B1 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/10/47/QmSUpUn6pUms7Wxegb4vVUDeAbjCzrfraWNf47M5i1Pzdp.mxl` | B1 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/2/25/QmciYjkeJXrMHAaaAAbfiUo9RCGJbw8paprJ5shUGMj4PY.mxl` | B2 | XML Swan Song SerenadeD957No4-dminor 01-11-20 | Franz Schubert(1797 - 1828) | (work key B2) | FALSE drop: Schwanengesang No.4 Serenade, the eval song is Die Stadt (same set) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/12/5/QmU6iGJJMgakeZVwLQh3kGKNAYi5pfR2LFQF5zcUDvGhaL.mxl` | B1 | La danse macabre - melodía | Transcripción: Dario R. Hernán | collabscore:Camille Saint-Saëns:Danse macabre (Mélodie) | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/4/34/QmeNbCM8jt7Tt7jVNuyaWcZwZFFwP7uQTP8DFHq3m6VJVn.mxl` | B1 | Beethoven Rasumovsky Quartet I:iii Adagio arr. gui | Beethoven | openscore-quartets-camera:String Quartet No.1, Op.18 No.1 | FALSE drop: other quartet (Rasumovsky Op.59 No.1; the eval work is Op.18 No.1) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/13/14/QmVCq9vkLWJBG96TmSRNyBCBcZmTFA6fi3QqT4uXDhodBk.mxl` | B1 | Ave Maria | Franz SchubertArr. Robert W. H | olimpic:6389103 | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/9/38/QmRq9gnf3wgJYk8L5VuzkXxCD6RGQxJKVDiknjXenZZpD5.mxl` | B1 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/7/34/QmPNDphJzmNpSi63aWLL71Qu7VerxNCahXwKdb8JPtyPYT.mxl` | B1 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/14/25/QmWikheENT9orh2M7RRhv4aMyAQxKcodkqVj2ufsS7bMra.mxl` | B1 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/14/36/QmWp8kGykQqu57Vtv4Sx2kk97Faia6w7FDjNhUQeSPWDHE.mxl` | B1 | Wiegenlied Jig | Johannes Brahms (Op.49 No.4 18 | openscore-lieder-camera:Fünf Lieder, Op.49 | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |
| `mxl/7/20/QmPFQZeVnLpVk8bmcBaBuM6goEzx9RTSXhHUzbf2oUvzLm.mxl` | B1 | LULLABY (Brahms) - Johannes Brahms | NA | olimpic:5098678 | true version (title and composer name the eval work; see tables (a)/(b) for key and bars) | out/barrier_sample.tsv, out/barrier.json, out/candidates2.tsv |

15 rows.

### Meaning for the 512k no-dedup set (INFERRED)

- The chain excludes an unchanged eval line 98.2% of the time (44 of 2,422 stay in; n=1 build), so even an exact copy is not safe by construction; the two causes are written above with the rule that fails.
- Versions: of 36 verified versions in the pool, 9 have a matched line, 19 produced builder lines at all (the builder drops systems under 29 notes), 17 produced none. Caught share by work: Danse macabre, Mermaid's Song and Ave Maria through at least one version; Wiegenlied none (0 of 7 versions, 5 gave lines).
- A title barrier is cheap (15 drops, 2 false) and covers 13 of 36 verified versions, including all copies that carry the composer and the song name; it does not cover tune copies without a composer. The two together (barrier plus chain) leave the tune copies of an anonymous melody to the chain.
- Decision for the Manager (not taken here): the data say the pool holds few versions of eval works, the chain misses most arrangements, and a name barrier removes the ones that carry names. The count of lines that remain is in tens, not thousands, in the sample searched; the search recall is not known (translated titles, no composer).

---

# Round 1 (history, numbers unchanged; the unexplained control misses of round 1 are explained in round 2)

Worker report, unaudited. Question: how well does the leak chain (v1, v2, v1b, work key) catch other versions of eval works that sit in the no-dedup PDMX pool?

caught: 2 of 3

M is 3, not 50. I searched 221 eval works and only 3 have a hand-verified other version in the 182,842-score one-part pool (the 182,845 of D-2026-11-10-e minus the 3 rows the work key removes at selection, `pool_counts.json` below). The 50-work target cannot be met by title and composer search: the eval works are mostly obscure OpenScore Lieder, CollabScore pieces and quartets, PDMX is MuseScore.com uploads, and the multi-track versions (voice plus piano) are outside the one-part pool. To still get a measurement on 50 works I planted transformed eval lines (Table 3, 50 eval pages); that tests the transformations, not real arrangements.

## What was done

1. Eval works (221): the 180 OLiMPiC-scanned songs of data/eval/olimpic-scanned/manifest.jsonl (tuning 100, confirm 80), the 10 works of openscore-lieder-camera, the 7 of openscore-quartets-camera, and the 24 CollabScore works (eval/eval_works.jsonl). Sampling rule: none needed, all 221 are searched; the only seeded choice is the order and cap for rendering, md5("0"+work id+mxl) (not reached: 11 versions, no cap hit). The 309 musicorpus-test pages (Catalan manuscripts, 43 works with page-long titles) were not searched.
2. Pool: ops/render_lines.select_scores logic copied without the deduplication filter (ops/arrangement_probe/find_versions.py); counts check against D-2026-11-10-e. Candidates: composer surname (firewall.keys.surname) found in PDMX composer, artist or title, and difflib ratio >= 0.75 between the bare titles or all distinctive words contained; second pass title-only with >= 3 distinctive words; third looser pass (ratio >= 0.5 or one shared distinctive word, ops/arrangement_probe/loose_pass.py). I read the candidates and decided each by title, composer, bars, key and first pitches (Table 0). Search recall is limited to titles in the same language: a song under a translated title is not found, so M is a lower bound.
3. Lines: the hand-verified versions were rendered with the builder's own process_score (ops/render_lines.py imported, unchanged), both renderers, note threshold 29, into data/datasets/arrangement-leak-probe (scratch). The builder drops systems with fewer than 29 notes, which removes most lines of the short Wiegenlied copies before the chain sees them. The chain was run as ops/chain_render_lines.sh does after its build step: train/leak_check_lines.py (v1), ops/leak_check_lines_v2.py --merge, ops/leak_check_lines_v1b.py --merge, firewall/leak_record.py, 6 workers, under systemd-run MemoryMax=16G (ops/arrangement_probe/assemble_and_chain.sh, log out/chain.log). The work key is applied at selection (render_lines.select_scores), not per line; it is read from the pool listing.
4. Planted lines: 50 OLiMPiC-scanned eval pages (tuning and confirm; one system each) chosen by md5("0"+page id) order, each turned into one line per group through the builder's label_system (MusicXML to ekern). Transposition is exact on the MusicXML (pitches respelled, key signature moved), rhythm changes are on the ekern. Worked example for page o1117 (ident, +2, halved): ops/arrangement_probe/out/planted_example.txt; key signature `*k[b-e-a-]` becomes `*k[b-]`, G becomes A, 16th durations become 32nd. A 'top part only' group could not be built: the eval answers hold one score-part.

## Result in words

- Real versions: 3 of 11 verified versions (27%) have a line the chain excludes; 8 of 11 (73%) pass. Per line: 10 of 67 builder lines are matched, 57 pass. Per work: Danse macabre caught (both versions), Ave Maria caught through one of two versions (the 26-bar two-part copy; the 28-bar one-part copy passes), Brahms Wiegenlied (Op.49 No.4, in the camera Lieder set) not caught: 7 versions, 5 gave lines, none matched. v1 and v2 matched the same 10 lines; v1b matched none (it judges only the short lines v1 cannot judge).
- The work key removed none of the 11 verified versions at selection (they are in the pool by definition). Over the whole PDMX listing it removed 3 one-part rows: two false (Dichterliebe "Summer Rain", a pop piece) and one 'Berceuse de Brahms' I could not confirm as a version. Reason seen in the data: the Wiegenlied copies carry the composer text "Johannes Brahms (Op.49 No.4 1868)", from which firewall.keys.surname returns "1868"; the OLiMPiC eval keys use the set title ("Op.52" for Ave Maria), and the PDMX title "Ave Maria" has no opus number.
- 5 of the 11 versions are in the deduplicated 42,409 pool as well (Table 4), so the dedup curve already holds them: Lullaby (Brahms, not caught), both Ave Maria (one caught), both Danse macabre (caught). The other six (the Wiegenlied copies) are removed by dedup.
- Planted lines (Table 3): the chain is blind to the key and to the rhythm. +2 semitones, +7 semitones (another key) and halved rhythm give exactly the same numbers as the unchanged line, and doubled rhythm too. It errs toward exclusion for those changes: nothing transposed or retimed slipped through that the unchanged line did not. What passes is 2 of 50 unchanged eval lines (o0226, o2411; both multi-spine lines with `*^` splits; I did not find why, the eval pages are in eval_grams.json), so even an exact copy escapes about 4% of the time (n=1 build, 50 lines). v1b matches only 5 of 50 per group because the lines are long and v1 judges them.
- Which side it errs on: for transposition and rhythm, safe (excludes). For re-arrangement (other voicing, texture, melody-only, different part split) it errs the other way: the Brahms Wiegenlied copies, the 28-bar Ave Maria and the Lullaby carry the same tune in another layout and pass. The chain compares interval 6-grams of the melodic lines and 16-interval runs, so it needs the same melodic line cut the same way in both scores.

## What it means for the 512k no-dedup set (INFERRED, not measured at that size)

- Prevalence is small: 11 verified versions among 182,842 scores for 221 eval works, 57 uncaught lines of 67; scaled to a 512k-line set drawn from nearly the whole pool the same 11 versions give about 57 lines, 0.011% of the lines. That is a lower bound because title search misses translated titles and other spellings; recall of the search was not measured.
- The chain does not make the no-dedup pool arrangement-safe in principle (73% of the versions found pass), but the number of such lines found is tiny. D-2026-11-10-e item 3 condition ("the chain misses many arrangements, the no-dedup series is then not run") is not met in count of lines and is met in share of versions. The decision is the Manager's; I did not take it.
- Cheap hardening if the series is run: drop pool scores whose PDMX title or song name word-matches an eval title for the same composer or has no composer and matches by title (the 11 found here would go), and fix surname() for composer fields that end in a year or parenthesis. Both would be new code; none was written.
- Not tested: multi-track PDMX versions (outside the one-part pool), versions in other source sets (humdrum, IMSLP-derived), and arrangements of the musicorpus-test works.

## Tables (pasted from tool output)

### Table 0: hand review of candidate versions (out/versions_hand.tsv; verdict 'version' or 'discard' with the reason)

| work | PDMX title | PDMX composer | bars | key (sharps) | time | verdict | reason |
|---|---|---|---|---|---|---|---|
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | -3 | 3/4 | version | title Wiegenlied, composer Brahms (Op.49 No.4 in composer field), 17 bars, 3/4; key differs by copy |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | 1 | 3/4 | version | title Wiegenlied, composer Brahms (Op.49 No.4 in composer field), 17 bars, 3/4; key differs by copy |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | 1 | 3/4 | version | title Wiegenlied, composer Brahms (Op.49 No.4 in composer field), 17 bars, 3/4; key differs by copy |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | -3 | 3/4 | version | title Wiegenlied, composer Brahms (Op.49 No.4 in composer field), 17 bars, 3/4; key differs by copy |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 17 | -1 | 3/4 | version | title Wiegenlied, composer Brahms (Op.49 No.4 in composer field), 17 bars, 3/4; key differs by copy |
| brahms_wiegenlied_op49_4 | Wiegenlied Jig | Johannes Brahms (Op.49 No.4 18 | 17 | 1 | 6/8 | version | Wiegenlied Jig: same tune, 6/8 rhythm (rhythm variant) |
| brahms_wiegenlied_op49_4 | LULLABY (Brahms) - Johannes Brahms | NA | 17 | -5 | 3/4 | version | LULLABY (Brahms), 17 bars, 3/4, key Db, 2 parts; PDMX group title 5 Lieder Op.49 |
| brahms_wiegenlied_op49_4 | Berceuse de Brahms | J. Brahms | 19 | 1 | 3/4 | discard | Berceuse de Brahms: 19 bars, first pitches do not follow the Wiegenlied; already work-key excluded; not counted |
| schubert_ave_maria_d839 | Ave Maria | Schubert | 28 | -2 | 4/4 | version | Ave Maria, Schubert, 28 bars, Bb |
| schubert_ave_maria_d839 | Ave Maria | Franz Schubert | 26 | -2 | 4/4 | version | Ave Maria D.839, Franz Schubert, 26 bars, Bb |
| saint_saens_danse_macabre | Danse Macabre | Camille Saint-Saëns | 113 | -2 | 3/4 | version | Danse Macabre, Camille Saint-Saens, 113 bars, 527 notes |
| saint_saens_danse_macabre | La danse macabre - melodía | Transcripción: Dario R. Hernán | 113 |  |  | version | La danse macabre melodia, transcription of the same piece, 113 bars, 531 notes |
| saint_saens_danse_macabre | Danse Bacchanale-VC | Saint-Saëns | 388 | -1 | 4/4 | discard | Danse Bacchanale (Samson et Dalila): other piece |
| beach_year_spring | Beach Spring | NA | 44 | 2 | 3/2 | discard | Beach Spring: composer NA, eval pages of that file are Op.44 No.3 not the Spring song; cannot confirm |
| barnby_beggar_maid | Barnby in A minor | J Barnby | 14 | 0 | 4/4 | discard | Barnby in A minor: cannot confirm it is The Beggar Maid |
| beethoven_op18_1 | Beethoven Rasumovsky Quartet I:iii Adagi | Beethoven | 86 |  |  | discard | Rasumovsky Op.59 No.1 Adagio arr. guitar: other quartet |

### Table 1: every hand-verified version, lines the builder produced and which rule excluded them

| work | PDMX title | PDMX composer | key (sharps) | bars | builder lines | work key at selection | v1 | v2 | v1b match | cannot judge | any match | version caught |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | -3 | 17 | 0 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 1 | 17 | 1 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | 1 | 17 | 1 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | -3 | 17 | 0 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied | Johannes Brahms (Op.49 No.4 18 | -1 | 17 | 1 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | Wiegenlied Jig | Johannes Brahms (Op.49 No.4 18 | 1 | 17 | 1 | no | 0 | 0 | 0 | 0 | 0 | NO |
| brahms_wiegenlied_op49_4 | LULLABY (Brahms) - Johannes Brahms | NA | -5 | 17 | 4 | no | 0 | 0 | 0 | 0 | 0 | NO |
| schubert_ave_maria_d839 | Ave Maria | Schubert | -2 | 28 | 15 | no | 0 | 0 | 0 | 0 | 0 | NO |
| schubert_ave_maria_d839 | Ave Maria | Franz Schubert | -2 | 26 | 16 | no | 4 | 4 | 0 | 0 | 4 | yes |
| saint_saens_danse_macabre | Danse Macabre | Camille Saint-Saëns | -2 | 113 | 16 | no | 4 | 4 | 0 | 0 | 4 | yes |
| saint_saens_danse_macabre | La danse macabre - melodía | Transcripción: Dario R. Hernán |  | 113 | 12 | no | 2 | 2 | 0 | 0 | 2 | yes |

### Table 2: per eval work (M = works with at least one verified version)

| eval work | versions | with builder lines | versions caught | caught by work key at selection | work caught (any version) |
|---|---|---|---|---|---|
| brahms_wiegenlied_op49_4 | 7 | 5 | 0 | 0 | NO |
| schubert_ave_maria_d839 | 2 | 2 | 1 | 0 | yes |
| saint_saens_danse_macabre | 2 | 2 | 2 | 0 | yes |

caught: 2 of 3

per rule, works with at least one version line excluded by that rule: {"v1": 2, "v2": 2, "v1b": 0, "any line rule": 2}; works with a version excluded by the work key at selection: 0 of 3

versions: 11 verified, 9 gave at least one builder line, 3 caught (work key or a line); lines: 67 produced, matched by v1 10, v2 10, v1b 0, any rule 10, dropped as cannot judge 0

### Table 3: planted eval lines (50 OLiMPiC-scanned eval pages, one line per group per page)

| group | what was done | lines | v1 | v2 | v1b match | any match | cannot judge (dropped, no match) | passes the chain |
|---|---|---|---|---|---|---|---|---|
| ident | eval answer unchanged (control) | 50 | 48 | 48 | 5 | 48 | 0 | 2 |
| p2 | transposed up 2 semitones | 50 | 48 | 48 | 5 | 48 | 0 | 2 |
| p7 | transposed up 7 semitones (another key) | 50 | 48 | 48 | 5 | 48 | 0 | 2 |
| half | rhythm halved (durations x 1/2) | 50 | 48 | 48 | 5 | 48 | 0 | 2 |
| dbl | rhythm doubled (durations x 2) | 44 | 43 | 43 | 5 | 43 | 0 | 1 |

planted lines that PASS the chain (id, notes in line):
- planted/ident/o0226 (31 notes)
- planted/p2/o0226 (31 notes)
- planted/p7/o0226 (31 notes)
- planted/half/o0226 (31 notes)
- planted/ident/o2411 (53 notes)
- planted/p2/o2411 (53 notes)
- planted/p7/o2411 (53 notes)
- planted/half/o2411 (53 notes)
- planted/dbl/o2411 (53 notes)


### Table 4: which verified versions are in the deduplicated pool (out/dedup_flags.log)

```
brahms_wiegenlied_op49_4 M5i1Pzdp.mxl deduplicated=False
brahms_wiegenlied_op49_4 fsS7bMra.mxl deduplicated=False
brahms_wiegenlied_op49_4 EdFtBjUK.mxl deduplicated=False
brahms_wiegenlied_op49_4 8JPtyPYT.mxl deduplicated=False
brahms_wiegenlied_op49_4 XenZZpD5.mxl deduplicated=False
brahms_wiegenlied_op49_4 QeSPWDHE.mxl deduplicated=False
brahms_wiegenlied_op49_4 f2oUvzLm.mxl deduplicated=True
schubert_ave_maria_d839 jjwwRLqd.mxl deduplicated=True
schubert_ave_maria_d839 ujs4Li1m.mxl deduplicated=True
saint_saens_danse_macabre 824fSEPD.mxl deduplicated=True
saint_saens_danse_macabre cUDvGhaL.mxl deduplicated=True
in the deduplicated pool: 5 of 11
```

### Pool counts (out/pool_counts.json)

```
{
 "pdmx_rows": 254077,
 "tracks_ok": 188113,
 "excluded_eval_work": 3,
 "pool_no_dedup_after_wk": 182842,
 "dedup_flag_true_in_pool": 42409,
 "dropped_license_or_invalid": 5268
}
```

### Planted report (data/datasets/arrangement-leak-probe/planted_report.json)

```
{
 "pages_tried": 50,
 "pages_used": 50,
 "rows_by_group": {
  "ident": 50,
  "p2": 50,
  "p7": 50,
  "top": 0,
  "half": 50,
  "dbl": 44
 },
 "rejected": {}
}
```

## Files

ops/arrangement_probe/ (find_versions.py, loose_pass.py, composer_counts.py, evidence.py, render_versions.py, plant.py, assemble_and_chain.sh, analyze.py, dedup_flags.py; outputs in out/); scratch set data/datasets/arrangement-leak-probe (train.jsonl 311 rows, leak_check*.json). No existing file was edited; no commit.
