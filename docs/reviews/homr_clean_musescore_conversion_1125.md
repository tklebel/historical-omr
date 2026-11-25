HOMRMUSE: MuseScore share 18,304/20,794 files ok, 2,490 failed (1,431 SVG/XML measure-count mismatch, about 1,000 homr token/parse errors: staff merge 177, tuplet 170, backup duration 156, others; 45 zero lines); 162,261 new staff lines; final index 285,126 lines (Lieder 29,908, quartets 34,325, PDMX 175,356, GrandStaff 45,537), excluded ids 0, bad-vocabulary lines 0; CPU-h 8.96

# T208 MuseScore share of the clean homr training set, 2026-11-25
Worker T208 (sonnet). CPU only, cores 200-231, 8 workers, OMP_NUM_THREADS=4, systemd MemoryMax=32G. Labels: MEASURED = from a journal or command output. homr code (AGPL-3.0) imported unchanged from `data/tmp_homr_main/src`; our files are in `data/homr_clean/`.

## What was done
- `data/homr_clean/convert_musescore.py` (launcher `run_musescore.sh`, starts one Xvfb :597 with `data/tools/xvfb/Xvfb.hom`). Per file: MuseScore 3.6.2 exports MusicXML and page SVG (own HOME per job), homr's own `convert_xml_and_svg_file` cuts the staff images through the `-b white` rasteriser wrapper. For a file the Verovio run converted, homr's `_verovio_staffs` is replaced by "the parts in the Verovio journal lines, no new lines", so only the parts Verovio did not take get new lines and the Verovio lines stay as they were. A file where Verovio took all parts is not sent to MuseScore (5,348 files, ok, 0 lines). A file with no usable Verovio line (528 files) is converted fully by homr (8 ok). Output `converted/<kind>/<id>/ms/` (written in `ms.tmp`, renamed), journal `converted/journal_ms.jsonl` (20,794 unique ids, MEASURED), 20-minute alarm, resumable.
- Sample proof (`journal_ms_sample.jsonl`, same 200 files as `mstest/ids200.txt`): 185 ok, as in the earlier run (MEASURED; the same count, but 40 of the 200 were all-Verovio and were not run through MuseScore this time, so it is a count match, not a file-by-file match).
- Full run 02:12 to 05:01 UTC (wall 2.8 h at load about 60), journal total 8.96 CPU-h (MEASURED; the 8.9 estimate of T204 was right).

## Counts (MEASURED, journal_ms.jsonl)
| Source | files | ok | failed | new MuseScore lines |
|---|---|---|---|---|
| Lieder | 1,114 | 1,065 | 49 | 22,144 |
| quartets | 107 | 87 | 20 | 14,956 |
| PDMX | 19,573 | 17,152 | 2,421 | 125,161 |
| all | 20,794 | 18,304 | 2,490 | 162,261 |
Failed files with no Verovio line either: 520 (the Verovio run already failed on them: tuplets, octave shifts). Failed files where Verovio had succeeded: 1,970 (Verovio lines 941; the other cause is mostly the measure count in the 3.6.2 SVG not matching the MusicXML, 1,431 files, a MuseScore 3 vs 4 difference, INFERRED). Decision: as the brief says, their Verovio lines stay in the index; homr itself would drop the whole file. This leaves those 1,970 pieces with only the Verovio share of their lines (about 50% of single-staff parts). Say so in LIMITATIONS if trained.

## Final index (`data/homr_clean/index_final_vocabok.txt`, paths relative to `data/homr_clean/converted/`)
- All lines: Verovio 77,953 (`journal.jsonl`) + MuseScore 162,261 + GrandStaff 45,537 = 285,751 (`index_final_converted.txt`); no duplicate line.
- Exclusion (`filter_index.py`, `exclusion_ids.json`, default set without the OPTIONAL siblings): 0 dropped, 0 lines with an excluded id in the final file (the exclusion was applied before conversion). The 6 tests of `tests/test_homr_clean_exclusion.py` pass. GrandStaff: 0 lines from the 191 excluded rows (checked by row id). If the OPTIONAL sibling ids (set siblings of the OLiMPiC songs) were to be excluded too, 14,174 lines would go (MEASURED, `build_final_index.py count`).
- Vocabulary (`slice/scan_vocab.py`): 625 lines dropped (detachedLegato 508 and other articulations), 285,126 kept, 0 left with a missing symbol. Every png and tokens file in the final index exists (0 missing).
- Per source: Lieder 29,908, quartets 34,325, PDMX 175,356, GrandStaff 45,537. The GrandStaff conversion was resumed here (it had stopped at 32,430 of 53,691 rows): 45,537 rows ok (journal `gs_journal.jsonl`, 53,691 rows).
- Scripts: `build_final_index.py all|filter|count`.

## Steps per epoch (homr's formula, MEASURED token filter, formula READ)
`training/transformer/train.py:188-198`: per-device batch 16, gradient accumulation `max(1, 2 // world_size)`, so 32 samples per optimizer step on 1 or 2 GPUs and 64 on 4. `data_loader.py:136-170`: lines longer than 606 tokens (0 found) or with more than 5 ledger lines (8,185 found) are dropped, then 10% go to validation: of 285,126, 276,941 pass, validation 27,694, training 249,247.
- 1 or 2 GPUs: ceil(249,247 / 32) = 7,789 steps per epoch; 4 GPUs: 3,895.
- 6 epochs on 1 or 2 GPUs: 46,734 steps = 28.6 h at 2.2 s, 40.2 h at 3.1 s per step (4 GPUs: 23,370 steps, 14.3 to 20.1 h if the step time stayed the same, which is not measured).

## Not done / limits
- Images are MuseScore 3.6.2 renderings with homr's MuseScore 4 recipe replaced (fonts, spacing differ); tokens of MuseScore lines come from the 3.6.2 MusicXML, tokens of Verovio lines from the OpenScore/PDMX `.mxl`.
- No visual check of the new images beyond the earlier one (PNG exists for all lines; sizes not reviewed).
- Failure causes were grouped from the error text only; the measure-mismatch cases were not diagnosed individually.
- Xvfb :597 (pid 3039069, mine) stopped after the run; run_musescore.sh starts a new one if needed.
- Files: `convert_musescore.py`, `run_musescore.sh`, `build_final_index.py`, `converted/journal_ms.jsonl`, `index_final_converted.txt`, `index_final_noexcl.txt`, `index_final_vocabok.txt`, logs `convert_musescore.log`, `gs_convert_resume.log`; state `WORKER_STATE_HOMRMUSE.md`.
