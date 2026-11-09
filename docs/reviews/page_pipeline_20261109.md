# Page pipeline and its measured floor (2026-11-09)

Worker report for docs/reviews/plan_fable_20261109.md sections 3-4 and PLAN_v2 Part G rule 9. CPU only, no model output scored, no GPU, nothing committed.
Code: eval/page_pipeline.py (detector, checks, stitchers), eval/page_floor.py (floor and detector report), eval/lmx_parts_worker.py (LMX in its own venv), tests/test_page_pipeline.py.
Raw outputs: data/runs/page_floor/{reports,logs}/ (every number below is pasted from those files). eval/harness.py was not touched (another worker has it modified); sealed_access.jsonl last modified 2026-11-07, not by this work; no `score()` call was made (see "Scoring").

## 1. Detector choice

Chosen default: Audiveris 5.9.0 run only to its GRID step (staves, systems, brace/barlines; about 5 s per page on CPU, no weights, AGPL used as an external program as the project already does) for the system boxes, plus the classical barline counter of eval/system_cut.py inside each Audiveris system for bar counts. The page is rescaled to width 1024 and deskewed first, then upscaled to about 300 dpi for Audiveris. Classical-only (system_cut.py) stays as `detect()`; it is the fallback and the comparison.
Why: measured on the annotated layouts below, Audiveris finds the right number of systems on 62/64 Lieder, 230/252 quartet and 137/172 collabscore pages against 51, 199 and 67 for the classical detector; the classical one splits staves of thick binarised scans into extra systems (lieder p015: 5 systems found, 3 real). Counting barlines is where classical is better than Audiveris GRID (33 vs 20 exact on Lieder in a first trial), hence the hybrid.
Checked and not used:
- copista (Apache-2.0, weights public): its systems and bars come from hand-written rules (front.py) on top of a 28M symbol detector; no standalone system detector, and a full run is CPU minutes per page (docs/COPISTA_NOTES.md; code not re-read now).
- Zeus / OLiMPiC code (local clones data/raw/git/zeus, olimpic-icdar24): Zeus reads pre-cut staves or grandstaves (README, model-snapshots.md "input_subdivisions"); OLiMPiC's system finder (find_systems_in_svg_page) works on rendered SVG, not photos. Not usable on scans.
- SMT / SMT++ clones: file listing only (no detector named); SMT++ reads whole pages, SMT systems. I did not read their papers or code for this.
- rokot-omr-2b: page pipeline unreleased (per the review).
- Learned detector of our own: none needed yet (section 6).
Audiveris numbers already in the project (baselines run 2026-10) used the same program; its earlier page outputs agree on system count with the annotation on 63/63 Lieder and 214/230 quartet pages (new-system tags in its MusicXML, counted ad hoc; not a stored result).

## 2. Pipeline and merge rule

detect(gray) / detect_audiveris(path, cache) -> systems with staff block, x-extent, n_staves, bar count, crop rows (midway between systems; full width). crop_images() cuts them. check_layout() rejects: no systems, system without barlines, differing staves per system, overlap or wrong order, and a distance between two consecutive systems more than 1.8 times the smallest on the page (a system lost between them; needs 3 or more systems). check_stitch() adds: one text per system, each text's measure count equal to the detector's bar count, kern spine count equal to staves, and stitch() must not raise. A page with any reason is rejected: the caller scores it as no output.
stitch(texts, fmt), systems top to bottom, part by part:
- kern: spine columns concatenated down the page. One exclusive line, one `*-` at the end; comments and barline numbers dropped; the repeated clef/key/meter/staff lines of a later system dropped when equal to the carried state, kept when changed; the opening barline of a later system and the final `==` of an earlier one become one `=`. Every system must have the same spine set, else Mismatch. A system that opens with `*^` or closes with `*v` (spines split across a barline) is handled.
- LMX (one part only in the format): per part index, measures concatenated; only the head of the first measure of a later system is touched (key, time, clef[+staff] equal to state dropped, changed kept). A multi-part system is its per-part strings joined by "\n<part>\n"; part count must match.
- ABC: bodies appended per voice, one line per system; header once; M:, L:, K: that differ from the carried value become an inline field. Tested on synthetic systems only; no floor measured (needs xml2abc and abc2xml + MuseScore, the heavy route).
Known blind spot (a test documents it): two systems with the same measure count and the same header swapped with each other pass every check; nothing in the text says where a system sits. A missing system at the top or bottom of the page, and a missing system on a 2-system page, are not caught by layout either (no pitch to compare).

## 3. Test (tests/test_page_pipeline.py)

12 tests. Synthetic 4-system page: detector finds [4,4,4,4] bars, 2 staves; planted missing middle system rejected (gap), planted missing text rejected, planted swapped detector order rejected (out_of_order), planted swapped texts of unequal length rejected (measure count mismatch). Red first: with PAGE_PIPELINE_BREAK=1 (checks replaced by accept-all) `2 failed, 10 passed` (the missing-system test and the swap test); normally `12 passed`. A real bug was found by the floor, not by the unit tests, and then pinned with a test: one-staff LMX parts write `clef:G2` without `staff:1`, which my first stitcher did not drop (quartet floor +0.0075, then +0.0001 after the fix).

## 4. Floor (ground truth only)

Per page, format F in {kern, LMX}: whole = GT page -> text -> convert -> frozen scorer (conversion floor, no cut); oracle = GT page cut into systems by the annotated layout -> per-system text -> stitch -> convert -> scorer. Stitching cost = oracle minus whole on pages where both converted. Every page is scored, a page the converters cannot handle counts as no output (NED 1), as the harness does.
Annotated layout: Lieder and quartets = `new-system`/`new-page` tags of the GT MusicXML; collabscore = the dataset's IIIF per-measure zones grouped into systems (image-based, not the MusicXML tags); polish-scores has no layout, so its cuts are ARBITRARY (about 4 measures, at barlines where the spines are back to the base columns) and only the stitcher is tested there.
kern texts are cut out of the whole-page kern (musicxml2hum, converter21 for collabscore where musicxml2hum segfaults on all 172 pages), only **kern spines kept, so the pieces are substrings of the page text. LMX texts are per-system slices linearised by the lmx package, parts joined. Converted back with hum2xml (+ merge to one 2-staff part for piano) and the Delinearizer, scored with the pinned musicdiff 646bef94 exactly as harness._score calls it (same command and parser), outside the look ledger and without writing data/eval/results.
All figures are single runs of deterministic code (n_seeds not applicable; no model).

Pooled OMR-NED (lower is better), from the logs:
    polish-scores kern whole: pooled OMR-NED 0.0000 over 112 pages, 0 pages dropped or crashed (counted as NED 1)
    polish-scores kern oracle: pooled OMR-NED 0.0023 over 112 pages, 0 pages dropped or crashed (counted as NED 1)
    openscore-lieder-camera kern whole: pooled OMR-NED 0.1249 over 64 pages, 0 pages dropped or crashed (counted as NED 1)
    openscore-lieder-camera kern oracle: pooled OMR-NED 0.1296 over 64 pages, 0 pages dropped or crashed (counted as NED 1)
    openscore-quartets-camera kern whole: pooled OMR-NED 0.0855 over 252 pages, 0 pages dropped or crashed (counted as NED 1)
    openscore-quartets-camera kern oracle: pooled OMR-NED 0.0859 over 252 pages, 0 pages dropped or crashed (counted as NED 1)
    collabscore kern whole: pooled OMR-NED 0.2950 over 172 pages, 0 pages dropped or crashed (counted as NED 1)
    collabscore kern oracle: pooled OMR-NED 0.2967 over 172 pages, 0 pages dropped or crashed (counted as NED 1)
    openscore-lieder-camera lmx whole: pooled OMR-NED 0.0648 over 64 pages, 0 pages dropped or crashed (counted as NED 1)
    openscore-lieder-camera lmx oracle: pooled OMR-NED 0.0648 over 64 pages, 0 pages dropped or crashed (counted as NED 1)
    openscore-quartets-camera lmx whole: pooled OMR-NED 0.0654 over 252 pages, 0 pages dropped or crashed (counted as NED 1)
    openscore-quartets-camera lmx oracle: pooled OMR-NED 0.0655 over 252 pages, 0 pages dropped or crashed (counted as NED 1)
    collabscore lmx whole: pooled OMR-NED 0.3088 over 172 pages, 0 pages dropped or crashed (counted as NED 1)
    collabscore lmx oracle: pooled OMR-NED 0.3094 over 172 pages, 0 pages dropped or crashed (counted as NED 1)

Stitching cost on the pages where both conversions worked, and failures (from the reports below): kern polish +0.0023 (112 pages), Lieder +0.0047 (63 of 64), quartets +0.0004 (250 of 252), collabscore +0.0018 (167 of 172); LMX Lieder +0.0000 (61 of 64), quartets +0.0000 (241 of 252), collabscore +0.0006 (162 of 172).
Reading: the stitcher itself costs under 0.005 OMR-NED on every set; the big numbers are the conversion floor (kern and LMX leave out lyrics, dynamics, directions and text that the scorer counts: Lieder kern 0.125, LMX 0.065; collabscore 0.30 and 0.31) and pages the converters cannot read (LMX linearizer failures: 3 Lieder, 11 quartet, 10 collabscore pages; kern 1, 2, 5). These bound what ANY model in that format can reach on the set, with perfect reading. The floors are for the formats as produced by musicxml2hum / lmx, not for our own target normalisers (train/kern_target.py ekern, which is GrandStaff-only and cannot write 4-staff quartets).
Not covered: ABC floor; the abc/ekern normalised forms; Polish in LMX (kern set).

## 5. Detector loss (default detector = Audiveris hybrid; classical shown for LMX runs)

"Detected (loose)": page counts as correct when check_layout passes and the number of systems equals the annotated one; its text is then the oracle text, every other page is scored as no output. This assumes that equal count in order means correct crops, which the data cannot confirm (no boxes for the camera sets). "Strict" also requires the bar count of every system to equal the annotated measure count (bar counting errors count against it). Collabscore has real boxes: "box match" = vertical IoU of 0.5 with an annotated system, one to one. Strict interval recall/precision = a detected system's cumulative measure range equals an annotated system's.
The detector parameters (system_cut CONFIGS[0], Audiveris defaults, the 1.8 pitch ratio) were fixed before measuring and not tuned on these pages; but system_cut.py was written on these very Lieder/quartet photos for the dev2 ingester (quarantined), so the classical numbers are not independent of them. Choosing Audiveris over classical was done from these test annotations (2 candidates).

Raw reports follow (kern = default format shown; LMX in full for both detectors).

### openscore-lieder-camera.lmx.audiveris
    == openscore-lieder-camera lmx detector=audiveris: 64 pages; pipeline errors 3 ['p001', 'p049', 'p052']
    detector layout check rejects 6 of 64 pages
    system count equal on 62 of 64 pages; bar counts per system identical on 38
    strict system match (same measure interval): recall 148/242 = 0.612, precision 148/233 = 0.635
    layout check rejects 0 of the 38 pages whose bar counts equal the annotation
    detected layout (loose): 58 of 64 pages accepted, pooled OMR-NED 0.1130
    detected layout (strict): 38 of 64 pages accepted, pooled OMR-NED 0.4488
    whole: pooled OMR-NED 0.0648 (0 pages without a score)
    oracle: pooled OMR-NED 0.0648 (0 pages without a score)
    on the 61 of 64 pages where whole-page and stitched conversion both produced a file: whole 0.0417, oracle 0.0417, stitching cost +0.0000
    no output at all: pooled OMR-NED 1.0000

### openscore-lieder-camera.lmx.classical
    == openscore-lieder-camera lmx detector=classical: 64 pages; pipeline errors 3 ['p001', 'p049', 'p052']
    detector layout check rejects 14 of 64 pages
    system count equal on 51 of 64 pages; bar counts per system identical on 33
    strict system match (same measure interval): recall 143/242 = 0.591, precision 143/257 = 0.556
    layout check rejects 0 of the 33 pages whose bar counts equal the annotation
    detected layout (loose): 50 of 64 pages accepted, pooled OMR-NED 0.1852
    detected layout (strict): 33 of 64 pages accepted, pooled OMR-NED 0.4811
    whole: pooled OMR-NED 0.0648 (0 pages without a score)
    oracle: pooled OMR-NED 0.0648 (0 pages without a score)
    on the 61 of 64 pages where whole-page and stitched conversion both produced a file: whole 0.0417, oracle 0.0417, stitching cost +0.0000
    no output at all: pooled OMR-NED 1.0000

### openscore-quartets-camera.lmx.audiveris
    == openscore-quartets-camera lmx detector=audiveris: 252 pages; pipeline errors 11 ['p030', 'p045', 'p061', 'p109', 'p124']
    detector layout check rejects 34 of 252 pages
    system count equal on 230 of 252 pages; bar counts per system identical on 126
    strict system match (same measure interval): recall 661/1029 = 0.642, precision 661/1039 = 0.636
    layout check rejects 2 of the 126 pages whose bar counts equal the annotation
    detected layout (loose): 218 of 252 pages accepted, pooled OMR-NED 0.1213
    detected layout (strict): 124 of 252 pages accepted, pooled OMR-NED 0.3707
    whole: pooled OMR-NED 0.0654 (0 pages without a score)
    oracle: pooled OMR-NED 0.0655 (0 pages without a score)
    on the 241 of 252 pages where whole-page and stitched conversion both produced a file: whole 0.0465, oracle 0.0465, stitching cost +0.0000
    no output at all: pooled OMR-NED 1.0000

### openscore-quartets-camera.lmx.classical
    == openscore-quartets-camera lmx detector=classical: 252 pages; pipeline errors 11 ['p030', 'p045', 'p061', 'p109', 'p124']
    detector layout check rejects 63 of 252 pages
    system count equal on 199 of 252 pages; bar counts per system identical on 115
    strict system match (same measure interval): recall 628/1029 = 0.610, precision 628/1145 = 0.548
    layout check rejects 2 of the 115 pages whose bar counts equal the annotation
    detected layout (loose): 189 of 252 pages accepted, pooled OMR-NED 0.2025
    detected layout (strict): 113 of 252 pages accepted, pooled OMR-NED 0.4107
    whole: pooled OMR-NED 0.0654 (0 pages without a score)
    oracle: pooled OMR-NED 0.0655 (0 pages without a score)
    on the 241 of 252 pages where whole-page and stitched conversion both produced a file: whole 0.0465, oracle 0.0465, stitching cost +0.0000
    no output at all: pooled OMR-NED 1.0000

### collabscore.lmx.audiveris
    == collabscore lmx detector=audiveris: 172 pages; pipeline errors 10 ['p024', 'p030', 'p033', 'p034', 'p140']
    detector layout check rejects 88 of 172 pages
    system count equal on 137 of 172 pages; bar counts per system identical on 47
    strict system match (same measure interval): recall 182/543 = 0.335, precision 182/638 = 0.285
    box match (vertical IoU >= 0.5): recall 500/543 = 0.921, precision 500/638 = 0.784
    layout check rejects 2 of the 47 pages whose bar counts equal the annotation
    detected layout (loose): 81 of 172 pages accepted, pooled OMR-NED 0.6111
    detected layout (strict): 45 of 172 pages accepted, pooled OMR-NED 0.7571
    detected layout (geo): 81 of 172 pages accepted, pooled OMR-NED 0.6111
    whole: pooled OMR-NED 0.3088 (0 pages without a score)
    oracle: pooled OMR-NED 0.3094 (0 pages without a score)
    on the 162 of 172 pages where whole-page and stitched conversion both produced a file: whole 0.2810, oracle 0.2816, stitching cost +0.0006
    no output at all: pooled OMR-NED 1.0000

### collabscore.lmx.classical
    == collabscore lmx detector=classical: 172 pages; pipeline errors 10 ['p024', 'p030', 'p033', 'p034', 'p140']
    detector layout check rejects 149 of 172 pages
    system count equal on 67 of 172 pages; bar counts per system identical on 18
    strict system match (same measure interval): recall 150/543 = 0.276, precision 150/859 = 0.175
    box match (vertical IoU >= 0.5): recall 426/543 = 0.785, precision 426/859 = 0.496
    layout check rejects 6 of the 18 pages whose bar counts equal the annotation
    detected layout (loose): 20 of 172 pages accepted, pooled OMR-NED 0.8885
    detected layout (strict): 12 of 172 pages accepted, pooled OMR-NED 0.9321
    detected layout (geo): 20 of 172 pages accepted, pooled OMR-NED 0.8885
    whole: pooled OMR-NED 0.3088 (0 pages without a score)
    oracle: pooled OMR-NED 0.3094 (0 pages without a score)
    on the 162 of 172 pages where whole-page and stitched conversion both produced a file: whole 0.2810, oracle 0.2816, stitching cost +0.0006
    no output at all: pooled OMR-NED 1.0000

### polish-scores.kern.audiveris
    == polish-scores kern detector=audiveris: 112 pages; pipeline errors 0 []
    detector layout check rejects 41 of 112 pages
    whole: pooled OMR-NED 0.0000 (0 pages without a score)
    oracle: pooled OMR-NED 0.0023 (0 pages without a score)
    on the 112 of 112 pages where whole-page and stitched conversion both produced a file: whole 0.0000, oracle 0.0023, stitching cost +0.0023
    no output at all: pooled OMR-NED 1.0000

### openscore-lieder-camera.kern.audiveris
    == openscore-lieder-camera kern detector=audiveris: 64 pages; pipeline errors 1 ['p001']
    detector layout check rejects 6 of 64 pages
    system count equal on 62 of 64 pages; bar counts per system identical on 38
    strict system match (same measure interval): recall 148/242 = 0.612, precision 148/233 = 0.635
    layout check rejects 0 of the 38 pages whose bar counts equal the annotation
    detected layout (loose): 58 of 64 pages accepted, pooled OMR-NED 0.1763
    detected layout (strict): 38 of 64 pages accepted, pooled OMR-NED 0.4771
    whole: pooled OMR-NED 0.1249 (0 pages without a score)
    oracle: pooled OMR-NED 0.1296 (0 pages without a score)
    on the 63 of 64 pages where whole-page and stitched conversion both produced a file: whole 0.1196, oracle 0.1244, stitching cost +0.0047
    no output at all: pooled OMR-NED 1.0000

### openscore-quartets-camera.kern.audiveris
    == openscore-quartets-camera kern detector=audiveris: 252 pages; pipeline errors 2 ['p036', 'p206']
    detector layout check rejects 34 of 252 pages
    system count equal on 230 of 252 pages; bar counts per system identical on 126
    strict system match (same measure interval): recall 661/1029 = 0.642, precision 661/1039 = 0.636
    layout check rejects 2 of the 126 pages whose bar counts equal the annotation
    detected layout (loose): 218 of 252 pages accepted, pooled OMR-NED 0.1418
    detected layout (strict): 124 of 252 pages accepted, pooled OMR-NED 0.3859
    whole: pooled OMR-NED 0.0855 (0 pages without a score)
    oracle: pooled OMR-NED 0.0859 (0 pages without a score)
    on the 250 of 252 pages where whole-page and stitched conversion both produced a file: whole 0.0827, oracle 0.0831, stitching cost +0.0004
    no output at all: pooled OMR-NED 1.0000

### collabscore.kern.audiveris
    == collabscore kern detector=audiveris: 172 pages; pipeline errors 5 ['p060', 'p061', 'p063', 'p093', 'p139']
    detector layout check rejects 88 of 172 pages
    system count equal on 137 of 172 pages; bar counts per system identical on 47
    strict system match (same measure interval): recall 182/543 = 0.335, precision 182/638 = 0.285
    box match (vertical IoU >= 0.5): recall 500/543 = 0.921, precision 500/638 = 0.784
    layout check rejects 2 of the 47 pages whose bar counts equal the annotation
    detected layout (loose): 81 of 172 pages accepted, pooled OMR-NED 0.6104
    detected layout (strict): 45 of 172 pages accepted, pooled OMR-NED 0.7642
    detected layout (geo): 81 of 172 pages accepted, pooled OMR-NED 0.6104
    whole: pooled OMR-NED 0.2950 (0 pages without a score)
    oracle: pooled OMR-NED 0.2967 (0 pages without a score)
    on the 167 of 172 pages where whole-page and stitched conversion both produced a file: whole 0.2825, oracle 0.2843, stitching cost +0.0018
    no output at all: pooled OMR-NED 1.0000

Summary of the detector (Audiveris hybrid): system count equal to the annotation on 62/64 Lieder, 230/252 quartet, 137/172 collabscore pages; strict interval recall/precision 0.612/0.635 Lieder, 0.642/0.636 quartets, 0.335/0.285 collabscore (bar counting is the weak part: exact bar counts on only 38/64, 126/252, 47/172 pages); collabscore boxes recall 0.921, precision 0.784 (500 of 543 annotated systems found; 138 detected systems unmatched). Loose detected-layout floor: Lieder 0.1130 (LMX) / 0.1763 (kern) vs oracle 0.0648 / 0.1296; quartets 0.1213 / 0.1418 vs 0.0655 / 0.0859; collabscore 0.6111 / 0.6104 vs 0.3094 / 0.2967. The layout check rejects 6 (Lieder), 34 (quartets) and 88 (collabscore) pages; I did not split the loss between rejected pages and wrong layouts.
The layout check rejected 0 of 38 (Lieder) and 2 of 126 (quartets) pages whose bar counts were exact (false rejects), and 2 of 47 on collabscore. Polish: no annotation; the check rejects 41 of 112 pages, recall unknown.
Collabscore pages are orchestral/chamber pages with 2-9 parts and large format: the detector is poor there and the floor is high; I would not use collabscore as a headline set for a page pipeline until system detection is fixed.

## 6. What could not be done, and open items

- Detector recall/precision on Polish (no layout annotation) and for the camera sets by geometry (only measure intervals, no boxes). Only collabscore has boxes.
- Detector loss is reported with oracle texts (a perfect reader on each detected crop), not with the true per-crop text, so wrong crops that happen to have the right count are not charged.
- ABC floor (route needs xml2abc, abc2xml and MuseScore under Xvfb; not run). The ABC stitcher is unit-tested only.
- The floors use musicxml2hum/lmx formats, not our own kern/LMX normalisers; a model trained on ekern for quartets would need a multi-spine ekern first.
- 1.8 pitch ratio and one-per-detector settings untuned; a missing first or last system is not detectable without GT.
- An opus-auditor read of 20 stitched GT pages (Part G rule 9) is not done; this report is the input for it.
- GPU estimate if a learned system detector were wanted: not needed for this deliverable. A YOLO-style box detector fine-tuned on about 20k rendered pages (Verovio gives system boxes) is about 5-10 GPU-h on one H100 plus the render job on CPU; real-scan robustness would then still have to be measured on a held-out annotated set that does not exist yet (dev2 quarantined). INFERRED, not measured.
- Operational: three scoped polish runs died with exit 143. Cause: OOM kill inside the 32G scope after about 70 s (journal: "killed by the OOM killer"), from an unbounded loop in my cut helper on spine-split kern; fixed and bounded; final polish run peak memory 0.82 GB (systemd MemoryPeak). One run was briefly unscoped; killed by pid and rerun under a unit with MemoryMax=32G.
