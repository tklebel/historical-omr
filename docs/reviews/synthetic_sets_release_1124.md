# Synthetic line sets: what we hold, how good they are, what is left to integrate (2026-11-24T09:40Z)

Question from Ruggero (via the Manager): release "the synth transcriptions of the highest quality" (OLiMPiC-style rendered lines and any machine transcription of best quality) together with the unlabelled scans. Worker report, read-only, unaudited. Every number names its source. "Not measured" means no file or command gave it. No upload, no GPU, no web access. Counting commands were `wc -l` on train.jsonl and `find <dir>/images -type f | wc -l`, run from /data/nfs/ruggsea/historical-omr on 2026-11-24.

## 1. Sets we hold

Rows are lines of a training file (one system of music per row, one image). "Usable" is rows left after the leak chain (SIZE.json other_units.training_lines_external_usable_after_leak_chain, file dated 11-22 12:47Z). All sets are training-side only; the eval sets are not in this table.

| Set (data/datasets/...) | Rows (train.jsonl) | Image files on disk | Usable after leak chain | Target fields |
|---|---|---|---|---|
| olimpic-synthetic | 14,390 | 0 in the folder; PNGs are in raw/olimpic-1.0-synthetic/samples: 17,945 (train 15,014 + dev 1,438 + test 1,493 listed in samples.*.txt) | 8,219 (13,043 after leak_check.json only; work_exclusion.json removes 417 songs, 5,396 lines, that share an IMSLP file or work with an eval item; union 8,219, from the 11-24 cold audit) | ekern |
| olimpic-synthetic-norm | 14,390 | none (same images) | 8,219 (see the row above) | ekern (one dialect) |
| olimpic-synthetic-lmx | 14,390 | none (same images) | not in SIZE.json | ekern, lmx, lmx_tokens |
| grandstaff | 41,598 | 41,598 | 37,571 | ekern |
| grandstaff-norm | 41,598 | none (same images) | 37,571 | ekern |
| smoke-grandstaff | 2,000 | 2,000 | not measured | ekern |
| pdmx-piano | 80,002 | 81,002 (1,000 not named by any row) | 75,136 | ekern |
| pdmx-piano-norm | 80,002 | none (same images) | 75,136 | ekern |
| rendered-32k-lmx | 32,000 (+61 ekern-only rows in train_ekern_only.jsonl) | 32,359 | 27,255 | ekern, lmx, lmx_tokens |
| rendered-128k-lmx | 156,290 (+427 ekern-only) | 158,316 | 128,571 | ekern, lmx, lmx_tokens |
| scratch-v1c-train8000 and -norm | 8,000 | none (points at the OLiMPiC synthetic PNGs) | 8,000 | ekern, lmx, lmx_tokens (norm: ekern) |
| scratch-v1c-controls-work, arrangement-leak-probe-controls (and -v1c) | 2,422 each | none | 44 (13 for -v1c) | ekern; leak-chain test rows, not training data |
| arrangement-leak-probe | 311 | 67 | 66 | ekern, lmx, staves, work; leak test only |
| arrangement-leak-probe-r2 | 349 | 105 | 86 | same; leak test only |
| src-mix-32k (real-source lines, our render) | 32,000 | none in the folder (images in the 22 src-* folders) | not measured | ekern |
| the 22 src-* folders | 192,859 lines built in total (SIZE.json built.value); 88,984 usable after leak check v1 | not counted | see left | ekern |

Dev and test files: none of our jsonl files holds a dev or test split. OLiMPiC dev/test lists exist only as raw/olimpic-1.0-synthetic/samples.dev.txt (1,438) and samples.test.txt (1,493). GrandStaff dev/test: the HF card says val 4,623 and test 7,661; those rows are not in our train.jsonl and I did not count them on disk.

Other rendered sets in data/datasets: none found beyond this list (listing of data/datasets, 41 folders). data/eval has no rendered training sets.

Do not release the arrangement-leak-probe, controls or scratch-v1c-controls sets as data: they are test fixtures made from eval answers (the controls are the unchanged eval answers of the OLiMPiC scanned pages, ops/arrangement_probe; docs/reviews/arrangement_leak_1110.md).

### Renderer, source scores, licence

| Set | Renderer and version | Source scores | Licence of the source scores | Licence of the code that made it |
|---|---|---|---|---|
| olimpic-synthetic (+ -norm, -lmx, scratch-v1c-train8000) | MuseScore 3.6.2 (OLiMPiC Makefile install-musescore; build.py calls musescore_corpus_conversion for mxl, svg, png). The archive ships finished PNGs, so the version the authors used is inferred from the Makefile, not stated in the archive | OpenScore Lieder (olimpic README line 18) | Dataset: CC BY-SA (raw/olimpic-1.0-synthetic/README.md and LICENSE; olimpic README "Licenses"). Original OpenScore Lieder terms: not read here (the HF copy guangyangmusic/OpenScore-Lieder is tagged cc-by-4.0) | MIT, "Copyright 2024 Jiří Mayer" (data/raw/git/olimpic-icdar24/LICENSE.txt) |
| grandstaff (+ -norm, smoke) | Not stated in the HF card; the SMT paper names Verovio (docs/sota_data_plan.md line 18). Version: not measured | PRAIG GrandStaff, kern scores from Humdrum collections (list not read here) | Card: license mit (data/raw/hf/PRAIG__grandstaff.../README.md). docs/sota_data_plan.md says the paper gives CC BY-SA 4.0: the two disagree. Licence of the underlying kern scores: not measured. Other Humdrum collections in our own table carry notices that restrict (hackathon_licence_bundling_1124.md section 7), so the MIT tag may not cover them | PRAIG's rendering code: not read here |
| pdmx-piano (+ -norm) | Verovio, one system per chunk of 2 to 6 measures (train/build_pdmx_lines.py docstring). Version: requirements.txt pins verovio==6.3.0 and .venv holds 6.3.0 now; build_report.json does not record the version used on 10-21 | PDMX (zenodo 15571083 r4), solo-piano scores, 14,585 scores kept | PDMX.csv license field, counted over the kept lines: publicdomain 49,138 lines, cc-zero 30,864 lines (join of train.jsonl ids to PDMX.csv, 2026-11-24). Only license_conflict False rows are selected. The field is the uploader's declaration; I did not verify it per score | ours: train/build_pdmx_lines.py. No licence file in the repo root; release_build/LICENSE (Apache-2.0) is the planned release licence |
| rendered-32k-lmx | Half MuseScore 3.6.2, half Verovio (build_report.json lines_by_renderer 16,000 / 16,000; ops/render_lines.py line 63 for MuseScore) | PDMX one-track, deduplicated; 9,491 scores | publicdomain 20,385 lines, cc-zero 11,615 (same join) | ours: ops/render_lines.py, same note; its system-splitting code is imported from the MIT OLiMPiC repo |
| rendered-128k-lmx | same; musescore 77,284 lines, verovio 79,006 (build_report.json) | PDMX one-track, deduplicated; 32,993 scores | cc-zero 80,884 lines, publicdomain 75,406 | same |
| src-mix-32k and the src-* sets | Verovio (train/build_source_lines.py imports the PDMX chunking and rendering) | the 22 converted real sources | per source, see docs/reviews/hackathon_licence_bundling_1124.md section 8 and release_build/table/sources.tsv. Of the 32,000 lines: tier A (open) 3,836; C (non-commercial) 6,326; D (custom terms) 9,107; E (unknown) 12,494; Debussy 237 held with C | ours; same note |

Notes on the table. Ekern conversion in every set uses musicxml2hum (humlib); its version is not recorded in any build report: not measured. A render takes the tier of its source text (rule in hackathon_licence_bundling_1124.md section 2); that is a reading, not a ruling. I did not read the MuseScore or Verovio licence texts and give no ruling on images those tools produce.

## 2. Quality: what measures how good a synthetic transcription is

There is no direct test of a rendered image against its label (no pixel or symbol check of render versus source score) for any set. The input audit of the rendered sets, row T65 (train/prereg/stage2_render_input_audit.md), has not been written: not measured. What exists is (a) the share of candidate lines that survive the filters, (b) the leak-chain survival, (c) the OMR-NED of a model trained on the set, scored on the OLiMPiC scanned tuning set (1,396 lines, lower is better).

### (c) Like-with-like score, same recipe

Same model (SMT, 10.9 M parameters, from scratch), same 8,000 lines, 40,000 steps, batch 16, same scorer (eval/harness.py hash a54b911a7e2d358b), tuning dev only. From data/eval/results/*/olimpic-scanned.tuning*.json, recomputed 2026-11-24:

| Training set (8,000 lines) | OMR-NED mean | sd | Seeds | Source of files |
|---|---|---|---|---|
| olimpic-synthetic-norm | 0.4662 | 0.0056 | 3 | stage1n-data-recipe.olimpic-syn.n8000 + stage1n-data-recipe-seeds.olimpic-syn.n8000 s1, s2 |
| grandstaff-norm + olimpic-synthetic-norm mix | 0.4660 | 0.0023 | 3 | stage1n-data-recipe.mix.n8000 + seeds |
| grandstaff-norm | 0.8024 | n/a | 1 | stage1n-data-recipe.grandstaff.n8000 |
| pdmx-piano-norm | 0.8234 | 0.0154 | 3 | stage1b.pdmx.n8000 s0-2 (images padded x1.4 to match the dev staff gap) |
| pdmx-piano-norm, 16,000 lines | 0.7809 | 0.0122 | 3 | stage1b.pdmx.n16000 |
| pdmx-piano-norm, 32,000 lines | 0.7755 | 0.0044 | 3 | stage1b.pdmx.n32000 (confirm tier, seed 0, n=1: 0.7606, results/stage1b_table.md) |
| pdmx-piano-norm with scan-style damage (page), 8,000 | 0.8242 | 0.0071 | 3 | stage1c.pdmx.n8000.page |

Other runs on OLiMPiC synthetic 8,000 lines: LMX target 40,000 steps 0.3376 (sd 0.0123, n=5, format2.olimpic8k.lmx; scorer hash a54b911a7e2d358b, the same as the table above, corrected after the cold audit of 11-24; a different target format, so still a different row); and, with scorer hash 47ede4e5f495926e (not comparable with the table above): LMX 256,000 steps 0.2548 (sd 0.0147, n=3, smt.matched.lmx.256k); kern then LMX 256,000 steps 0.2601 (n=3); kern+sep+LMX 0.2518 (n=3). These are the best scores any model trained on one of our synthetic sets has reached on tuning dev.

Highest on this measure: OLiMPiC synthetic (0.4662, n=3; 0.2548 with LMX at 256,000 steps, n=3). Comparability (cold audit 11-24): the OLiMPiC synthetic mean and the mix mean each combine seed 0 on H100 with seeds 1 and 2 on RTX PRO 6000 Blackwell; all 9 PDMX runs and the GrandStaff run are H100; the 3 PDMX page-damage runs are Blackwell; the lines actually used are 7,986 (OLiMPiC), 7,988 (mix), 7,996 (GrandStaff) and 8,000 (PDMX), not exactly 8,000; no same-run H100 against Blackwell comparison exists, so the size of a card effect is unknown; the gap of 0.47 to 0.82 is far larger than any seed sd (0.016 or less), so the ranking holds. The cold audit also found that the 'leak chain' differs by set: the v1b results are merged into the rendered-32k and rendered-128k leak files but not into the olimpic-synthetic and pdmx-piano ones. Caution (audited: it is closeness, not a shared-score leak; the OLiMPiC train, dev and test partitions are disjoint by score id, and the synthetic training lines share zero score ids with the 100 tuning songs, but 348 training songs come from IMSLP files that also hold a tuning song and 404 songs (5,259 lines) share an opus-level work key with one; the README guarantees set-level separation only for the test partition): the test images are scans of OpenScore Lieder pages, and OLiMPiC synthetic is rendered from the same corpus with the same label recipe, so the score measures domain match as much as render quality. GrandStaff and PDMX are Verovio renders of other repertoire; they score 0.80 to 0.82 on the same eval, about 0.34 NED worse. I cannot separate "better transcription" from "closer to the test music" with the files we have. The PDMX curve goes from 0.8234 (8,000) to 0.7755 (32,000), so more PDMX lines help a little but do not reach OLiMPiC synthetic at 8,000.

No model trained on rendered-32k-lmx or rendered-128k-lmx has been scored: row T51 (check expects data/eval/results/smt.render*.lmx*) has not run. So the largest synthetic sets have no downstream quality number: not measured. No model trained on src-mix-32k has been scored either (row T111 built the set only).

### (a) Filter survival (build_report.json of each set)

| Set | Measure | Value |
|---|---|---|
| pdmx-piano | chunks cut / rendered candidates / kept | 108,080 / 87,820 / 80,002 (kept 74.0% of chunks); 5,799 dropped for an unknown token; 14,585 scores kept of 141,100 processed; 122,145 scores failed conversion with "1 kern spines" |
| rendered-128k-lmx (cap 40 render) | systems total / candidates / kept | 317,756 / 274,032 / 157,882 (kept 49.7% of systems; musescore 78,020 of 169,699 = 46.0%, verovio 79,862 of 148,057 = 53.9%) |
| rendered-128k-lmx | dropped for too few notes (below the sparsest 5% of OLiMPiC lines) | 95,655 systems (54,418 musescore, 41,237 verovio) |
| rendered-32k-lmx | systems total / kept | 89,202 / 32,281 (36.2%) |
| leak chain survival | usable / rows | rendered-128k 128,571 / 156,290 (82.3%); rendered-32k 27,255 / 32,000 (85.2%); pdmx-piano 75,136 / 80,002 (93.9%); grandstaff 37,571 / 41,598 (90.3%); olimpic-synthetic 8,219 / 14,390 (57.1%) after leak_check.json plus work_exclusion.json (13,043 / 14,390 = 90.6% with leak_check.json alone) |
| conversion floor of the label formats on real eval ground truth | OMR-NED of the MusicXML to label to MusicXML round trip, OLiMPiC scanned tuning, 1,396 lines | kern 0.1062, LMX 0.0318 (data/eval/results/oracle.kern-roundtrip, oracle.lmx-roundtrip; hash 47ede4e5f495926e, n=1 scoring). This is the eval ground truth, not a synthetic set |
| dialect normalisation check | identical MusicXML after normalising | GrandStaff 500 of 500, OLiMPiC 498 of 500 (train/prereg/stage1n-data-recipe.json data_note; 2 lose a printed courtesy flat) |

The leak chain over-excludes by about 4,300 lines (L-2026-11-11-a) and misses some arrangements (44 of 2,422 unchanged eval answers stay in, docs/reviews/arrangement_leak_1110.md). A release should apply the same exclusion list or say that it did not.

Verdict on quality, as far as files go: only OLiMPiC synthetic has a downstream score for a set with a clean label recipe; for the rendered PDMX sets only filter and leak rates exist.

### Machine transcriptions of best quality

None for the unlabelled pool. data/pools/scans.jsonl holds 240,378 page records (bsb_mdz 72,594; internet_archive 75,959; mzk-kramerius 91,520; slub-oai 305; data/pools/scans.summary.json) with fields library, item_id, page_index, sha, rights only: no transcription. Row T31 (pseudo-labels with a checker, due 12-22) has not started. ops/run_homr.py and ops/run_oemer.py outputs: only the scored result files exist (data/eval/results/homr-0.7.1, oemer-0.1.8, one json each); the per-page output folder was not found, count not measured. Machine outputs that do exist are on labelled eval pages: copista-28m-1.3.4 has entries in data/runs/copista-28m-1.3.4 for olimpic-scanned.tuning (1,395), musicorpus-test (319), openscore-lieder-camera (65), openscore-quartets-camera (253), polish-scores (114) (`ls | wc -l` per folder); our own models have 1,396 predicted lines per run in train/runs/*/pred/olimpic-scanned.tuning.jsonl. These are eval-set pages (tuning and test tiers) and must not enter a release or a training set.

Side note for the scans: rights strings in scans.jsonl (counted 2026-11-24): bsb_mdz 29,302 pages CC BY-NC-SA 4.0 and 43,292 public domain mark; internet_archive mixed (for example 3,248 + 553 CC BY-NC); mzk-kramerius 84,343 "accessibility:public; licenses:public" and 6,318 with an empty licence field. The string is what the host stated; no ruling is made here.

## 3. Still to download and integrate for "everything we found"

Sources: SIZE.json (11-22 12:47Z), data/sweep/funnel.tsv (394 rows: rejected 290, checked 75, in_dataset 22, converted 7), FUNNEL_COMPLETENESS.json (11-22 14:02Z), ledger `tasks.py show historical-omr` (161 rows: todo 78, done 77, blocked 4, verify 2). data/sweep/funnel_stage.tsv is stale (last written 11-12, 45 ids, last stage per id: in_dataset 26, converted 2, cleared 1, rest rejected or duplicate) and gives nothing newer than funnel.tsv. Today is 11-24; many ledger dates (11-20, 11-22) are already past and the rows are still todo.

| Item | Size (source) | Ledger row, eta | CPU or GPU hours | Blocks it |
|---|---|---|---|---|
| Real-source lines from the 22 in-dataset sources: only 32,000 of 192,859 built lines are in src-mix-32k; no model trained on it yet | built 192,859, usable v1 88,984 (SIZE.json) | T111 done 11-22 (set built); training rows T30 todo 12-08, T32 hero run todo 2027-01-12 | T30: about 1 H100-h per 40,000-step SMT run, 9 per 7B run (row text); build hours not measured | needs T26 and T30 results |
| 5 sources converted and leak-cleared but not built into lines: Cantus Ultimus Aquitanian (5 pages), MuseTrainer (239), Pepi-Frommelt (299), Slovenian folk ballads (221), SymbTr github (4,434; microtonal, DECISIONS.md line 206 says such sources stay outside totals) | 5,198 pages counted once per score (SIZE.json converted_measured.per_source) | no row | not measured | no row names the line build; a session must run train/build_source_lines.py |
| 2 sources converted that fail the round trip: vgmusic, midis101 | outside the page total (SIZE.json) | no row | not measured | they fail both formats; stay out |
| PRAIG/Solesmes_staffLevel (needs_access, 854 items, 597/170/87 splits) | 854 items, about 692 pages (SIZE.json estimates.potential) | no row (T73 is JAZZMUS, a different dataset) | not measured | access request not tracked in the ledger |
| JAZZMUS (PRAIG) | not in SIZE.json | T73 todo 11-24 | not measured | approval by the PRAIG maintainer (request filed 11-10) |
| 74 deferred scan catalogues (not downloaded), 26 of them with no estimate | 1,416,285 items estimated (SIZE.json other_units.scan_items) | no download row; T31 covers only the 240,378 pages already held | not measured | catalogue listing paused (T131 done: nothing new until the src-mix-32k model is trained); hosts walled or rate-limited |
| 240,378 unlabelled scan pages held | 240,378 pages (data/pools/scans.summary.json) | T31 todo 12-22 (pseudo-labels with checker, encoder pretraining, render reward); after T30 | pseudo-labelling hours not measured | T30 (12-08) |
| Walled hosts through Common Crawl (7 hosts) | data/enumerations/walled_cc_hosts.json | T101 done 11-20, T132 done 11-22; T150 todo 11-22 (verdict per host), T130 todo 11-20 (legal basis), T152 todo 11-22 (7 other tripped hosts), T153 verify 11-22 | index reads only; hours not measured | terms read per host; data.commoncrawl.org wall (T101 text) |
| 57 catalogues refused by robots, 54 open gaps, 23 of 379 catalogues fully enumerated | FUNNEL_COMPLETENESS.json | T112 todo 11-27 (data_complete flag; cannot be true before T150 and T152) | not measured | robots rules are respected; no change planned |
| Real scanned lines from the OLiMPiC training songs (419 IMSLP files, 1,095 scores; expected 7,000 to 10,000 lines) | 71 askable files / 299 scores after the library count | T46 blocked 11-24, T48 blocked 11-24, T49 blocked 11-19, T76 todo 11-22, T129 todo 11-22; T72 done: not possible as planned | not measured | IMSLP robots disallow /images/; T46 waits on the Manager |
| Rendered lines from OpenScore Lieder/Quartets and GrandStaff (rendered-128k holds PDMX only) | not measured | T147 todo 11-26; series row T68 todo 12-10 (after T51) | PDMX render cost 0.435 CPU-s per kept line: 128,000 lines = 15.5 CPU-h, 32,000 = 3.9 CPU-h (docs/reviews/render_builder_timing_1110.md, busy machine, one CPU); OpenScore and GrandStaff not measured | needs MusicXML for OpenScore not in eval pages |
| Input audit of rendered lines before step-2 runs | 41 samples | T65 todo 11-22 | not measured | not started (ledger audit 11-18) |
| Training on rendered sets 32k / 128k, 3 seeds each | 9 runs | T51 todo 11-27 | about 58 H100-h (row text); T67 control runs todo 12-05 | T65 (T69 is done) |
| No-dedup 512k render and 128k control | not built | T66 todo 11-20 (past), T67 todo 12-05 | 62 CPU-h for 512,000 lines (timing doc) | only if T65 shows the leak chain catches arrangements |
| Handwritten-looking lines (Smashcima) 16,000 | 16,000 | T52 todo 12-01 | not measured | after T50 (verify) |
| Funnel not stale: apply found rows, merge funnel ledger | 146 vs 133 gap | T6 todo 11-22 | not measured | not started |
| Remaining eval-set ingests (mensural, PRAIG/SMB) | not training data | T40 todo 11-23, T42 todo 11-22 | not measured | not started |

### Date by which everything found could be integrated, from the existing ledger dates

- Rows that integrate found data into training lines: T147 11-26, T51 11-27, T112 11-27 (data-complete flag), T68 12-10 (OpenScore and GrandStaff series). The latest is T68, 2026-12-10.
- Unlabelled scans integrated (pseudo-labels, pretraining): T31, 2026-12-22.
- Everything used in one training run: hero run T32, 2027-01-12.
- So by the ledger: 2026-12-22 for "found data integrated", 2027-01-12 for "used in the hero run". These dates assume rows start on time; several rows above are already past their date and not started.
- Items with no ledger row, hence no date: building lines from the 5 cleared converted sources; Solesmes_staffLevel access and download; download of the 74 deferred scan catalogues (1,416,285 items); the 57 robots-refused catalogues. Rows with a date but blocked: T46, T48, T49 (waiting on the Manager); T49's date 11-19 is already past.

## Not measured

- A direct test of rendered image against its label for any set (T65 input audit not written).
- Downstream score for rendered-32k-lmx, rendered-128k-lmx, src-mix-32k (no run yet; T51 due 11-27).
- Separation of render quality from domain match for the OLiMPiC synthetic advantage.
- Verovio version used for grandstaff and for pdmx-piano on 10-21 (only the present pin 6.3.0); musicxml2hum version for any set.
- Licence of the underlying GrandStaff kern scores; original OpenScore Lieder licence; per-score check of the PDMX licence field.
- GrandStaff val/test rows on disk.
- Per-page outputs of ops/run_homr.py and ops/run_oemer.py (folder not found); machine transcriptions of the unlabelled pool (none exist).
- Usable-after-leak counts for olimpic-synthetic-lmx, smoke-grandstaff, src-mix-32k.
- CPU or GPU hours for every remaining item that shows "not measured".

VERDICT: DRAFT (cold audit 11-24 FAIL on four points, corrected here; re-audit before it reaches Ruggero; see synthetic_sets_audit_1124.md)
