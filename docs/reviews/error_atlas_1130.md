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
| musvit40k.ft s0 (Ruggero's run) | /data/nfs/datasets/historical-omr/runs/musvit40k.ft.s0 (copied by Ruggero); SMB converted on hel from its LMX rows | 0.2096 | 0.1348 |

Waiting for predictions (#146): musvit40k.ft s1, both40k, combo40k, the other 40k quick tests, round C s1 and s2, the hero checkpoints.

## What the counts say
Share of true notes read right, and the split of note mistakes (added notes included) by group:

| model | set | notes right | Timing | Pitch | Harmony | Missing or extra | largest kinds |
|---|---|---|---|---|---|---|---|
| homr 0.7.1 | OLiMPiC | 93.5 % | 49 % | 25 % | 12 % | 14 % | tuplet lost 2,207, accidental from key 466 |
| round C s0 | OLiMPiC | 86.8 % | 54 % | 15 % | 13 % | 17 % | tuplet lost 4,570, tuplet added 1,080 |
| musvit40k.ft s0 | OLiMPiC | 83.8 % | 56 % | 17 % | 10 % | 17 % | tuplet lost 7,498, note added 1,028 |
| homr 0.7.1 | SMB | 89.2 % | 54 % | 14 % | 12 % | 20 % | tuplet added 2,617, note missing 825 |
| round C s0 | SMB | 90.2 % | 36 % | 16 % | 16 % | 32 % | note added 1,301, tuplet lost 1,159 |
| musvit40k.ft s0 | SMB | 92.4 % | 35 % | 20 % | 17 % | 29 % | tuplet lost 1,235, note missing 846 |

1. Tuplets are the largest single kind for every strong model on OLiMPiC. MuSViT s0 drops the tuplet on 7,498 true notes against 4,570 for round C s0. ops/error_anatomy.py says the same from the token side: MuSViT's gain over round C is on lines without tuplets (0.107 against 0.140 for s1), not on tuplet lines (0.340 against 0.334).
2. On SMB dev2 MuSViT s0 reads the most notes right of all models (92.4 %).
3. homr 0.7.1 writes no beams, hairpins, words, pedal or octave lines, and only 42 % of the ties on OLiMPiC; 38 % of its OMR-NED edits on OLiMPiC and 43 % on SMB are "wrong flag/beam".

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
