# Mahler prints from ARCHE through the page reader (2026-12-01)

Thomas Klebel, 2026-12-01. Scans from the Gustav Mahler archive on ARCHE (ACDH-OeAW, collection https://arche.acdh.oeaw.ac.at/browser/metadata/937838, Public Domain Mark) read with our best stack. There is no true score for these pages: nothing here is a score, and every statement about quality is from looking at a few pages. Not audited.

## What was run
- Reader: `hero1.mix50.s0.avgB` (averaged weights 96k to 256k, start 0; md5 bdc1d1ff...), beam 8 + bar-sum rerank per system. No voice-block reset.
- Cutter: homr 0.7.1 staff finder on CPU, through `ops/page_reader.py` of branch `exp/page-reader`.
- Code: `lab/arche_mahler/`. The beam step is a stand-in built from pushed parts, because `ops/page_reader_beam.py` was not on the remote. Run on mokosh with `transformers` 4.49.0 and torch 2.14.1 (CUDA); not compared with the lab's own GPU environment.

| Set (ARCHE id) | Kind | Pages taken | Pages with systems | Systems |
|---|---|---|---|---|
| 12 Gesänge aus "Des Knaben Wunderhorn", Heft II (980672) | voice and piano, print | 45 (whole set) | 35 | 138 |
| Das Lied von der Erde, piano two hands, Wöss (969551) | piano, print | 5 | 4 | 19 |
| Symphony No. 5, piano two hands (973263) | piano, print with pencil marks | 5 | 4 | 27 |
| Symphony No. 1, piano four hands (957137) | piano, print with pencil marks | 5 | 5 | 29 |
| Adagio of Symphony No. 10, piano four hands, Ratz (981721) | piano, print | 5 | 5 | 20 |
| "Death in Venice" Adagietto, piano two hands (973380) | piano, copy of a print | 5 (whole set) | 3 | 14 |

Pages without systems are covers, title pages and blank pages. In the five piano sets 108 of 109 systems converted to MusicXML; in the Wunderhorn set 138 of 138.

## Finding 1: a voice staff in the crop breaks the reading
The page reader cuts a system as the union of all its staves. On voice-and-piano pages the reader then gets three staves and writes two: the vocal line and the right hand are folded onto the upper staff, and in places the right hand is dropped.

![Three-staff crop: the right hand is missing](arche_mahler_1201/bad_wunderhorn_p10_s1_threestaff.jpg)

homr already separates the single voice staff from the braced piano pair. Keeping that (`lab/arche_mahler/find_units.py`) and cropping only the braced pair gives the reader the format it was trained on. Same system, piano staves only:

![Piano-only crop: both hands are read](arche_mahler_1201/good_wunderhorn_p10_s1_pianocrop.jpg)

All 138 Wunderhorn systems were recognised as one single staff plus one braced pair. The vocal line and the sung text are then absent from the output. This may also matter for the Lieder page-level number; not tested.

## Finding 2: piano prints read well
Pages looked at: Wunderhorn 10 and 16; `N_LE_31_10`, `N_V_31_08`, `N_I_34_009`, `N_X_31_11` (first three systems each). Notes, rhythm, key and clef changes follow the print on these.

![Symphony No. 5](arche_mahler_1201/good_sym5_p08_s1.jpg)
![Symphony No. 10, six sharps, both staves in bass clef](arche_mahler_1201/good_sym10_p11_s1.jpg)
![Das Lied von der Erde, with a glissando run](arche_mahler_1201/good_lied_p10_s3.jpg)

## What goes wrong
- **Slurs.** Notes are right, but a slur attaches to the wrong notes and engraves as a loop. Seen on several of the pages looked at.

![Slur misattached](arche_mahler_1201/bad_wunderhorn_p16_s3_slur.jpg)

- **Four hands on one system.** Where Primo and Secondo share a system (four staves), no braced pair is taken and the reader gets all four staves; it writes two and loses parts. 4 of 20 systems in set 981721.

![Four staves read as two](arche_mahler_1201/bad_sym10_p12_s2_fourstaves.jpg)

- **No braced pair found.** On pages 100 and 101 of set 969551 the finder returned lone single staves and groups of four unbraced staves; 11 of their 12 systems were not cut as a braced pair. A lone staff of rests is read with the wrong number of bars (below), and one lone staff did not convert.

![A lone staff: wrong number of bars](arche_mahler_1201/bad_lied_p100_s3_singlestaff.jpg)

- Text marks (instrument cues, "espr.", "glissando") are not transcribed. Dynamics and hairpins are placed loosely. Pencil marks on the Symphony No. 5 pages did not visibly disturb the reading.
- The cutter fired on a ruled ornament on the back cover of the Wunderhorn set (2 false systems).

15 of the 109 systems in the piano sets were not cut as a braced pair (the two cases above). Only `N_X_31_12` and `N_LE_31_100` of those were looked at.

## Where the files are
Everything (scans, crops, per-system text with all 8 hypotheses, MusicXML per system and per page, comparison images for every page, logs, code) is on the lab NFS, not in git:
`/data/nfs/datasets/historical-omr/shared/tklebel/arche_mahler_1201/` (in a checkout: `data/shared/tklebel/arche_mahler_1201/`, under the ignored `data/`).

- `wunderhorn_980672/compare_clean/` and `piano_sets/compare/`: scan above, reading below, one image per two or three systems.
- `wunderhorn_980672/out/` holds both runs: `...beam8rerank` (three-staff crops) and `...beam8rerank.pianocrop`.
- `wunderhorn_980672/compare_with_threestaff_reading/`: the same pages with the three-staff reading as a third panel.

## Not done
No score, no second reader, no check of the remaining pages. The voice staff is not read as its own part. Not recorded in DECISIONS.md or STATE.md: that is left to the records owner.
