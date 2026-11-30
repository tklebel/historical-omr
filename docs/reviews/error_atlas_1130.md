# Error atlas: every wrong note per model, OLiMPiC tuning and SMB dev2 (#143)

Mathias, 2026-11-30. Our own analysis next to ops/error_anatomy.py. OMR-NED (eval/harness.py) stays the project's score; nothing here changes it. No ledger rows.

## What it is
- `analysis/error_atlas.py` compares every prediction with the true MusicXML note by note. Bars are paired by position (by content when the bar counts differ), onset groups inside a bar and staff are aligned as sequences, so one wrong length is one mistake and not a shift of every later note. Every wrong true note gets exactly one kind: tuplet lost or added, dot, half or double length, wrong beat, accidental, accidental from a misread key, octave, octave under 8va, one or more staff steps off, chord tone missing or added, note or rest missing or added, line start (key, time, clef, bar count). Notation marks are counted per bar (Thomas Klebel's table: dynamics, hairpins, words, tuplet marks, slurs, beams, ties, articulations and more).
- `analysis/error_atlas_site.py` writes the data for `analysis/error_atlas_tool.html`, a local page: a chart of the mistakes by kind for every model on top, folders of kinds, every place a kind occurs, and for each place the scan, the true score and the prediction engraved with the wrong notes coloured. One page holds both sets (`data_olimpic/`, `data_smb/` next to the html, built separately; not in git, the SMB pages are CC BY-NC).
- Checks: the true score against itself gives 0 mistakes on all 1,396 OLiMPiC and all 909 SMB lines. For every model correct + wrong + not read = all printed true notes (78,948 OLiMPiC, 57,121 SMB). Every per-line result file used reproduces the pooled OMR-NED of the project's result file.
- `ops/error_anatomy.py` now also searches `ERROR_ANATOMY_PRED_ROOTS` (colon separated) for predictions, so it runs from accounts that cannot read train/runs.

## Models in the atlas (one random start each)
| model | source of predictions | OLiMPiC OMR-NED | SMB dev2 OMR-NED |
|---|---|---|---|
| homr 0.7.1 | project run (OLiMPiC), our run on hel (SMB, CPU, pip release) | 0.2016 | 0.2668 (ours, not a ledger row) |
| round C s0 (beat2.agerender.s0) | decoded on hel from the shared last.pt | 0.1967 | 0.1641 |
| musvit40k.ft s1 (Ruggero's run, the start hero 1 builds on) | /data/nfs/datasets/historical-omr/runs/musvit40k.ft.s1 (OLiMPiC and SMB converted by Ruggero) | 0.1752 | 0.1236 |
| musvit40k.ft s0 (Ruggero's run) | /data/nfs/datasets/historical-omr/runs/musvit40k.ft.s0 (copied by Ruggero); SMB converted on hel from its LMX rows | 0.2096 | 0.1348 |

Waiting for predictions (#146): musvit40k.ft s1, both40k, combo40k, the other 40k quick tests, round C s1 and s2, the hero checkpoints.

## What the counts say
Share of true notes read right, and the split of note mistakes (added notes included) by group:

| model | set | notes right | Timing | Pitch | Harmony | Missing or extra | largest kinds |
|---|---|---|---|---|---|---|---|
| homr 0.7.1 | OLiMPiC | 93.5 % | 49 % | 25 % | 12 % | 14 % | tuplet lost 2,207, accidental from key 466 |
| round C s0 | OLiMPiC | 86.8 % | 54 % | 15 % | 13 % | 17 % | tuplet lost 4,570, tuplet added 1,080 |
| musvit40k.ft s1 | OLiMPiC | 87.1 % | 55 % | 16 % | 11 % | 18 % | tuplet lost 4,959, note added 1,012 |
| musvit40k.ft s0 | OLiMPiC | 83.8 % | 56 % | 17 % | 10 % | 17 % | tuplet lost 7,498, note added 1,028 |
| homr 0.7.1 | SMB | 89.2 % | 54 % | 14 % | 12 % | 20 % | tuplet added 2,617, note missing 825 |
| round C s0 | SMB | 90.2 % | 36 % | 16 % | 16 % | 32 % | note added 1,301, tuplet lost 1,159 |
| musvit40k.ft s1 | SMB | 93.7 % | 37 % | 16 % | 17 % | 31 % | tuplet lost 768, note missing 764 |
| musvit40k.ft s0 | SMB | 92.4 % | 35 % | 20 % | 17 % | 29 % | tuplet lost 1,235, note missing 846 |

1. Tuplets are the largest single kind for every strong model on OLiMPiC. MuSViT s0 drops the tuplet on 7,498 true notes against 4,570 for round C s0. ops/error_anatomy.py says the same from the token side: MuSViT's gain over round C is on lines without tuplets (0.107 against 0.140 for s1), not on tuplet lines (0.340 against 0.334).
2. On SMB dev2 MuSViT reads the most notes right of all models (s1 93.7 %, s0 92.4 %). The two MuSViT starts differ a lot on OLiMPiC (87.1 % and 83.8 % of notes right; 4,959 and 7,498 lost tuplet notes): the start matters as much as the encoder for tuplets.
3. homr 0.7.1 writes no beams, hairpins, words, pedal or octave lines, and only 42 % of the ties on OLiMPiC; 38 % of its OMR-NED edits on OLiMPiC and 43 % on SMB are "wrong flag/beam".

## Where homr is right and we are wrong (true notes, homr 0.7.1 against each model, lines where both gave output)
| set | model | its wrong true notes | of them right in homr | largest kinds among those (the model's kind) | homr wrong, model right |
|---|---|---|---|---|---|
| OLiMPiC | round C s0 | 11,780 | 8,731 (74 %) | tuplet lost 3,138, tuplet added 1,006, chord tone missing 689, accidental 598, wrong beat 522, note missing 474, rest missing 426, rest length 378 | 2,481 |
| OLiMPiC | musvit40k.ft s1 | 10,864 | 8,467 (78 %) | tuplet lost 3,846, tuplet added 830, accidental 642, note missing 551, chord tone missing 515 | 3,133 |
| OLiMPiC | musvit40k.ft s0 | 13,514 | 10,696 (79 %) | tuplet lost 6,005, one staff step 755, accidental 732, chord tone missing 699, note missing 651, wrong beat 354 | 2,712 |
| SMB dev2 | round C s0 | 6,073 | 3,618 (60 %) | tuplet added 792, tuplet lost 639, note missing 334, half or double 318, chord tone missing 316 | 4,019 |
| SMB dev2 | musvit40k.ft s1 | 4,039 | 2,142 (53 %) | tuplet lost 411, tuplet added 300, half or double 264, note missing 229 | 4,577 |
| SMB dev2 | musvit40k.ft s0 | 4,826 | 2,693 (56 %) | tuplet lost 683, note missing 318, half or double 293, one staff step 254, accidental 239 | 4,341 |

On OLiMPiC homr is right on three quarters of the notes our models get wrong, and lost tuplets are the largest block by far (6,005 of MuSViT s0's 7,498). Where homr is wrong and we are right, the largest kinds are again tuplets (755 and 664) and accidentals from a misread key (369 and 402). On SMB the overlap is smaller and homr's own tuplet mistake goes the other way (it adds tuplets: 2,557 of its wrong notes are right in MuSViT s0). Ties are not a homr strength: homr writes only 42 % of the true ties on OLiMPiC.

Per-line numbers: docs/reviews/error_atlas_lines_1130.tsv (homr 0.7.1, round C s0, musvit40k.ft s0 and s1), one row per set, line and model (OMR-NED of the result file, printed true notes, true notes wrong, line failed, then the count of every kind in its unit), written by analysis/error_atlas_table.py. The homr comparison is printed by analysis/error_atlas_complement.py. Hero checkpoints are appended as rows with the same columns. The tool with its data: /data/nfs/datasets/historical-omr/shared/error_atlas_1130/index.html (open locally, needs internet once for Verovio).

## Limits
- The kinds are a heuristic alignment, not the scorer. Voices are ignored.
- Some marks of the OLiMPiC truth are not printed in the scans (about 15 % of bars with dynamics in a sample, tuplet numbers often).
- The SMB dev2 truth has no slurs, dynamics, tuplet marks, ornaments or pedal, carries a time signature on every line, lacks the key on 14 lines and puts cross-staff notes by hand, not by print (#146 item 4). Those parts of the SMB counts are truth properties.
- Token classes of ops/error_anatomy.py are not valid for homr (its output linearized to LMX gives class error rates above 1).

## Rebuild
```
python analysis/error_atlas.py OUT/build NAME=PRED_DIR [...]                        # ATLAS_MANIFEST=<manifest> for other sets
python analysis/error_atlas_site.py OUT/build OUT/site NAME=PRED_DIR:RESULT_JSON [...]
cp analysis/error_atlas_tool.html OUT/index.html; ln -s OUT/site/data OUT/data_olimpic   # data_smb likewise
```
RESULT_JSON is a result file with per-line pages (data/eval/results/... or ops/score_manifest.py output with pages).
