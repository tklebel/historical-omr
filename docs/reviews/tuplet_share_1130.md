# Tuplet and chord share, training sets against evaluation sets (2026-11-30)

Question (Ruggero, 22:20Z): does the training data under-represent tuplets, chords and dense lines compared with the test sets? CPU count only, written by the worker `tuplet-share`, reviewed by nobody yet.

## Method
- Text counted: the LMX field of each training row. Evaluation truth MusicXML (manifest `gt`, or `data/eval/smb-dev2/gt`) linearized with the stock LMX Linearizer, same piano-part choice as `train/lmxplus_target.py` (`ops/tuplet_share_lin.py`). 0 failures in 3,697 files.
- A note is a pitch token (letter plus octave, grace notes included). A tuplet note is a note followed by a tuplet-ratio word (`3in2`, `5in4`, ...) before the next note, rest, chord, backup, forward or measure token. Chord notes are the notes marked `chord`, that is the second and later notes of a chord (the first note of a chord is not counted). Accidentals are the 7 accidental words. Dotted notes are notes with at least one `dot`. Rests are `rest` and `rest:measure`.
- "Change" is more than one distinct key value, or more than one distinct time signature, inside the line. Time token and key token columns are the share of lines that carry any such token.
- Usable 8,219 OLiMPiC lines = 14,390 minus the union of `leak_check.json` excluded (1,347) and `work_exclusion.json` excluded_lines (5,396); the union is 6,171 (checked: 8,219 remain).
- Code: `ops/tuplet_share_lin.py`, `ops/tuplet_share_count.py`, `ops/tuplet_share_bins.py` (run under `systemd-run --user --scope -p MemoryMax=20G`).

## Table 1, per set (n lines and n notes in the first columns)
| set | n lines | n notes | lines w/ tuplet % | tuplet notes /100 | lines w/ chord % | chord notes /100 | notes/line mean | notes/line p90 | accid /100 | rests /100 | lines w/ time token % | lines w/ key token % | lines w/ key or time change % | dotted notes /100 |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| OLiMPiC synthetic train, all | 14,390 | 874,356 | 19.3 | 9.67 | 89.9 | 35.02 | 60.8 | 93 | 10.7 | 9.2 | 12.0 | 100.0 | 3.0 | 7.5 |
| OLiMPiC synthetic train, usable 8,219 | 8,219 | 473,560 | 16.8 | 8.24 | 89.3 | 33.54 | 57.6 | 85 | 11.8 | 9.7 | 11.9 | 100.0 | 2.9 | 7.6 |
| rendered-128k-lmx | 156,290 | 8,707,661 | 11.0 | 3.31 | 55.6 | 25.09 | 55.7 | 91 | 4.6 | 5.6 | 25.5 | 100.0 | 7.7 | 8.8 |
| rendered-plus-verovio-lmx | 78,984 | 4,501,214 | 11.5 | 3.75 | 58.3 | 25.71 | 57.0 | 92 | 4.8 | 5.6 | 24.0 | 100.0 | 7.9 | 8.8 |
| rendered-plus-musescore-lmx | 77,249 | 4,202,325 | 10.5 | 2.84 | 52.8 | 24.41 | 54.4 | 89 | 4.3 | 5.5 | 27.1 | 100.0 | 7.6 | 8.8 |
| EVAL olimpic-scanned tuning | 1,396 | 79,654 | 22.5 | 13.91 | 95.8 | 39.21 | 57.1 | 87 | 8.8 | 10.9 | 11.7 | 100.0 | 3.2 | 6.9 |
| EVAL smb-dev2 | 909 | 57,607 | 18.8 | 6.89 | 80.9 | 19.40 | 63.4 | 86 | 10.6 | 7.5 | 100.0 | 98.5 | 0.8 | 3.4 |
| EVAL olimpic-drawn | 1,392 | 79,210 | 22.6 | 13.99 | 95.8 | 39.11 | 56.9 | 87 | 8.8 | 11.0 | 11.8 | 100.0 | 3.2 | 7.0 |

Notes on the table:
- `rendered-plus-verovio-lmx` (78,984 rows, ids all `verovio/`) and `rendered-plus-musescore-lmx` (77,249 rows, all `musescore/`) hold rendered lines only; they contain no OLiMPiC rows. If the hero run mixes OLiMPiC lines in at training time, the mixed rate is higher than shown, and I did not see the mix recipe.
- `rendered-128k-lmx` is 156,290 rows (79,006 verovio plus 77,284 musescore), the union of the two.
- smb-dev2 truth has a time-signature token in every line, the OLiMPiC lines in about 12 percent; the rendered sets sit at 24 to 27 percent.
- olimpic-drawn truth is the same page list as olimpic-scanned tuning (same `gt`), so the two rows agree within 0.1 point; they are not independent.

## Table 2, OMR-NED by tuplet density of the true line
Bins use tuplet notes per 100 notes of the true line (truth linearization above). Source: `docs/reviews/error_atlas_lines_1130.tsv` (Mathias's per-line table, on main), which covers `homr-0.7.1`, `musvit40k.ft.s0` and `smt-beat2.agerender.s0` (one run each, so n runs = 1 per cell). It has no `musvit40k.ft.s1`, so the model here is `s0`; the totals differ from the 13,514 wrong notes and 6,005 lost tuplets quoted in the question (for `s0` the sums are 12,812 wrong and 7,498 lost on OLiMPiC tuning), so that figure came from another run or counting rule. "Wrong %" is wrong notes over true notes of the bin. n is the number of lines in the bin.

olimpic-scanned tuning: 1396 truth lines, 4188 atlas rows
| model | tuplet notes /100 | n lines | mean OMR-NED | median | true notes | wrong notes | wrong % | tuplets lost |
|---|---|---|---|---|---|---|---|---|
| homr-0.7.1 | 0 | 1,082 | 0.1606 | 0.1439 | 59,316 | 2,031 | 3.4 | 0 |
| homr-0.7.1 | 1-10 | 23 | 0.2146 | 0.1839 | 1,218 | 129 | 10.6 | 32 |
| homr-0.7.1 | 11-30 | 90 | 0.2563 | 0.1880 | 4,485 | 582 | 13.0 | 232 |
| homr-0.7.1 | >30 | 201 | 0.2905 | 0.1846 | 13,929 | 2,414 | 17.3 | 1,943 |
| musvit40k.ft.s0 | 0 | 1,082 | 0.1044 | 0.0637 | 59,316 | 3,975 | 6.7 | 0 |
| musvit40k.ft.s0 | 1-10 | 23 | 0.2145 | 0.2031 | 1,218 | 223 | 18.3 | 27 |
| musvit40k.ft.s0 | 11-30 | 90 | 0.2312 | 0.2329 | 4,485 | 670 | 14.9 | 227 |
| musvit40k.ft.s0 | >30 | 201 | 0.5035 | 0.6056 | 13,929 | 7,944 | 57.0 | 7,244 |
| smt-beat2.agerender.s0 | 0 | 1,082 | 0.1323 | 0.0649 | 59,316 | 4,342 | 7.3 | 0 |
| smt-beat2.agerender.s0 | 1-10 | 23 | 0.2262 | 0.1851 | 1,218 | 215 | 17.7 | 27 |
| smt-beat2.agerender.s0 | 11-30 | 90 | 0.2689 | 0.2534 | 4,485 | 746 | 16.6 | 282 |
| smt-beat2.agerender.s0 | >30 | 201 | 0.3225 | 0.1841 | 13,929 | 5,090 | 36.5 | 4,261 |

smb-dev2: 909 truth lines, 2727 atlas rows
| model | tuplet notes /100 | n lines | mean OMR-NED | median | true notes | wrong notes | wrong % | tuplets lost |
|---|---|---|---|---|---|---|---|---|
| homr-0.7.1 | 0 | 738 | 0.2441 | 0.2061 | 46,072 | 4,730 | 10.3 | 0 |
| homr-0.7.1 | 1-10 | 46 | 0.2136 | 0.1825 | 3,020 | 266 | 8.8 | 28 |
| homr-0.7.1 | 11-30 | 48 | 0.2464 | 0.2088 | 2,959 | 255 | 8.6 | 79 |
| homr-0.7.1 | >30 | 77 | 0.3143 | 0.2188 | 5,070 | 899 | 17.7 | 652 |
| musvit40k.ft.s0 | 0 | 738 | 0.1035 | 0.0526 | 46,072 | 2,692 | 5.8 | 0 |
| musvit40k.ft.s0 | 1-10 | 46 | 0.1421 | 0.0982 | 3,020 | 166 | 5.5 | 50 |
| musvit40k.ft.s0 | 11-30 | 48 | 0.1650 | 0.1392 | 2,959 | 280 | 9.5 | 149 |
| musvit40k.ft.s0 | >30 | 77 | 0.3056 | 0.1405 | 5,070 | 1,224 | 24.1 | 1,036 |
| smt-beat2.agerender.s0 | 0 | 738 | 0.1309 | 0.0655 | 46,072 | 3,717 | 8.1 | 0 |
| smt-beat2.agerender.s0 | 1-10 | 46 | 0.1851 | 0.1723 | 3,020 | 231 | 7.6 | 56 |
| smt-beat2.agerender.s0 | 11-30 | 48 | 0.2275 | 0.2176 | 2,959 | 413 | 14.0 | 176 |
| smt-beat2.agerender.s0 | >30 | 77 | 0.3081 | 0.1731 | 5,070 | 1,228 | 24.2 | 927 |

Reading: on OLiMPiC tuning the 201 lines with more than 30 tuplet notes per 100 hold 17.5 percent of the true notes and 62 percent of the `musvit40k.ft.s0` wrong notes (7,944 of 12,812); the 1,082 lines without tuplets are 74 percent of the notes and 31 percent of the wrong notes. The MuSViT model gets 6.7 percent of notes wrong on lines without tuplets and 57.0 percent on the densest bin; the beat2 model 7.3 and 36.5; homr 3.4 and 17.3. On smb-dev2 the same model is at 24.1 percent in the densest bin (77 lines).

## Ratios, evaluation over hero training data (tuplet notes per 100 notes; share of lines with a tuplet)
| evaluation set | vs rendered-plus-verovio-lmx | vs rendered-plus-musescore-lmx |
|---|---|---|
| OLiMPiC tuning (13.91; 22.5 %) | 3.7x (3.75); 2.0x (11.5 %) | 4.9x (2.84); 2.1x (10.5 %) |
| smb-dev2 (6.89; 18.8 %) | 1.8x; 1.6x | 2.4x; 1.8x |
| OLiMPiC synthetic train, usable (8.24; 16.8 %), for reference | 2.2x; 1.5x | 2.9x; 1.6x |

Other gaps against the hero sets: chord notes per 100 are 39.2 (OLiMPiC tuning) against 25.7 and 24.4; share of lines with a chord 95.8 against 58.3 and 52.8; accidentals per 100 are 8.8 against 4.8 and 4.3. Notes per line (mean 57 against 54 to 57, p90 87 against 89 to 92) are close, so line density in the sense of length is not the gap; tuplet, chord and accidental content is.

VERDICT: yes. The hero's rendered data has 3.75 (verovio) and 2.84 (musescore) tuplet notes per 100 notes against 13.91 on OLiMPiC tuning (ratio 3.7x and 4.9x lower) and 6.89 on smb-dev2 (1.8x and 2.4x lower); lines with a tuplet are 11.5 and 10.5 percent against 22.5 and 18.8; chord content is also about 1.5x lower. The OLiMPiC synthetic lines are the closest in kind (usable 8,219: 8.24 per 100, 1.7x below tuning), but are not part of the two rendered files. Caveat: the mix recipe of the hero run was not checked.
