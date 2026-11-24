# Clean homr retrain: preparation (T202), 2026-11-24

HOMRCLEAN: excluded 233 Lieder songs, 7 quartets (+7 content-flagged), 427 PDMX, 191 GrandStaff lines (112 real overlaps, 79 unparsable); final source index 20,800 entries, 0 eval ids (test passes, 6 tests); conversion 3.2 CPU-s per file (Verovio part only, 200 sample files), 4.9 CPU-h for the Verovio part of the full set; MuseScore 4.6.5 does not run on artemis (not installed; the AppImage download is refused by the github.com robots.txt through ingest/polite.py and was not circumvented).

Worker T202 (sonnet), nothing trained, no GPU. Report text written by the project session from the worker's final reply (the worker could not write files); worker files in data/homr_clean/ (PIPELINE.md with file:line, exclusion_ids.json, index/, index_siblings/, filter_index.py, build_exclusion.py, content_check.py, conversion_timing.jsonl), test tests/test_homr_clean_exclusion.py (commit 3362340d). homr code and weights are AGPL-3.0: this folder stays apart from our Apache code. Labels READ / MEASURED / INFERRED as in the worker.

## Pipeline (READ, details data/homr_clean/PIPELINE.md)
- `training/train.py transformer` trains TrOMR from scratch, 35 epochs, batch 16 with gradient accumulation 2, learning rate 1e-4. Data: OpenScore Lieder with the quartets, GrandStaff and 20,000 PDMX files, equal weights. 10% of lines are held out for validation as a line split, so the other lines of a song stay in training. MuseScore 4.6.5 is called through os.system in batches of 50 (convert_lieder.py:316-383, 866-882). Verovio renders 50% of single-staff parts and 10% of grand-staff parts (omr_datasets/verovio_staffs.py:26-27, 80-88); the rest go through MuseScore.

## Exclusion list (MEASURED on our local snapshots: Lieder 1,352 .mscx, quartets 122, PDMX.csv 254,077 rows)
| Source | Excluded | Why |
|---|---|---|
| OpenScore Lieder | 233 of 1,352 | the 180 OLiMPiC tuning and confirm songs; 20 more OLiMPiC dev/test songs not in our manifests; 5 camera-page songs; 28 flagged by content |
| StringQuartets | 7 of 122 (+7 content-flagged) | the 7 camera quartet works |
| PDMX | 3,869 in the whole csv, 427 inside homr's 20,000 | 138 same score or song, 3 found by hand, 3,484 flagged by content, plus 458 the project's PDMX pool had already dropped |
| GrandStaff | 191 of 53,882 Hugging Face lines | 156 in train (ids recomputed, same as the helper's) and 35 more in val and test; 112 real overlaps, 79 lines music21 cannot parse. The 191 are Hugging Face row ids, not homr file names |
Sibling removal (same opus) is written to index_siblings/ and is optional: +443 Lieder, +6 quartets, +197 PDMX; not the default because OLiMPiC itself trains on sibling songs of the same set. The content check flags 176 of the 180 OLiMPiC songs, so it works on this data; it also flags 28 more Lieder and 7 more quartets, mostly weak 12-18 note runs, and those are removed. It reuses pdmx_leak_check_v2.jsonl, which docs/EVAL_ORIGINS.md flagged as possibly stale: it can only over-exclude.
Which eval sets homr's sources could contain: OLiMPiC, Lieder camera, quartets camera: yes; CollabScore: yes, weakly (2 Debussy songs are OLiMPiC songs; 80 PDMX scores and 1 Lieder file flagged by content); MusiCorpus: 2 works by title (Valls; Haydn Theresienmesse in PDMX) plus weak content hits; Polish scores: no key possible (our manifest has no titles), 4 PDMX scores flagged by content.

## Index and test (MEASURED)
No homr index.txt exists anywhere: nobody has converted homr's sets. The worker wrote filtered SOURCE lists to data/homr_clean/index/: Lieder 1,119 (lost 233), quartets 108 (lost 14), PDMX 19,573 (lost 427), GrandStaff 0 (host grfia.dlsi.ua.es is tripped in ingest/polite.py; left tripped): 20,800 entries in all, 0 excluded ids. tests/test_homr_clean_exclusion.py (6 tests, pass): a planted Lieder, PDMX and quartet id is caught; the same lines pass when the exclusion set is empty; all 180 manifest songs are in the exclusion set. This index is source-level; filter_index.py must be run again on the real line-level index.txt after conversion.

## Conversion cost (MEASURED for the Verovio part only)
200 random files (90 Lieder, 10 quartets, 100 PDMX) through homr's own code for the part that needs no MuseScore (tokens from MusicXML plus the Verovio render): 195 of 200 ran. CPU-s per file: Lieder 2.04, quartet 39.4, PDMX 0.56, all 3.17. Full filtered set: about 17,570 CPU-s = 4.9 CPU-h for the Verovio part. MuseScore itself (the larger share, runs for every file not rendered by Verovio) was not measured; homr's own text says Lieder indexing 'can take up to several hours' on 8 processes.

## First full run (all INFERRED: no GPU step was timed)
About 215,000 lines, so an epoch is about 194,000 samples. homr says 2-4 days for 35 epochs on a 16 GB card (Training.md:59): one H100 about 20-76 H100-h, 0.6-2.2 h per epoch, until 200 steps are timed. A saved model per epoch: decode 200 OLiMPiC tuning lines at epoch 6 and go on if OMR-NED is under 0.30 with beam tokens present (the helper's rule; its origin not checked; homr main scores 0.1274 on tuning for scale). Needs: MuseScore by hand, GrandStaff data by another route, rsvg-convert (or the cairosvg stand-in in tools/bin), about 12 GB of disk.

## What did not hold (helper's numbers)
- 179 of 180 songs: lc6209608 is the only one of the 180 on homr's skip list (convert_lieder.py:160-172); about 2.6% of files also fail conversion (5 of 195), so about 175 would have been seen: 179 is an upper bound.
- 198 Lieder songs: reproduces as 233 (180 + 20 + 5 + 28). 136 PDMX scores: 138 in the whole csv but only 3 fall inside homr's 20,000 (427 with content flags and the pool's earlier drops). 156 GrandStaff lines reproduce (same ids) plus 35 in val and test.
- 'MuseScore 4.6.5 runs on artemis': not shown.
Held: commit 412ec80a, 35 epochs, the data mix, MuseScore 4.6.5.

## Open leaks and limits
- Second leak: homr's staff-relation models are trained on Lieder pages and PDMX renders (the worker's note; the Manager's finding): a clean transformer alone does not make end-to-end homr clean on OLiMPiC scanned. The segmentation net trains on DeepScoresV2; its overlap with our sets was not checked. Cost of retraining those: see the follow-up in this folder (T204).
- homr downloads main of Lieder and StringQuartets on the day it runs: rerun build_exclusion.py on that snapshot.
- 20 OLiMPiC test songs without a scanned page in our manifests were excluded by the synthetic split lists; whether the 200-song scanned test set has songs outside the dev and test split lists was not checked.
