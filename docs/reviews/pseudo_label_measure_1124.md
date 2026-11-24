# T163: transcribing whole public-domain scan pages on CPU, and how many lines the pseudo-label filter accepts (measured 2026-11-24)

Date (date -u, run right before writing): Tue Nov 24 09:56:13 UTC 2026. Code commit at the time: c25bd4dd (plus the new file ops/pl_measure.py). Plan and kill rule: docs/reviews/pseudo_label_ablation_plan_1124.md, docs/reviews/pseudo_label_prereg_issue41.md (GitHub issue 41).

ACCEPTED: 272 of 699 lines; ERROR: 88 of 100 sample lines

Scope (fixes after the cold audit of 11-24): this reader (format2.olimpic8k.lmx.s2), this detector (eval/page_pipeline.detect), 200 pages, one model read of 100 lines. No general claim about transcribing scans.

The error read of 100 accepted lines was done on 2026-11-24 by one sonnet agent, not a person and not cold (it compared the image against counts taken from the LMX text). 'Plausible' means only that staff count, clef and key agree; notes were not compared, so the true error is higher than 88. Cold audit of 11-24: 20 images re-read by the auditor, 14 wrong, 5 plausible, 1 undecidable, 20 of 20 agreeing with the agent. The filter rule (20 interval 6-grams, hit_max_len, leak threshold), the choice of detector and the sample draw (random.Random(0) of the 272 accepted lines) were all set after the preregistration (#41) and before the read (docs/reviews/pseudo_label_sample_read_1124.md): 88 wrong, 9 plausible, 3 cannot judge. The 3 "cannot judge" lines are not counted in the 88. The sample is in data/tmp-pl-sample/sample/ (index.tsv, 100 png + 100 .lmx.txt, not committed: data/ is gitignored). 

## Transcriber
- Model: train/runs/format2.olimpic8k.lmx.s2/last.pt, sha256 2bfb9754a3d7d38c9d4638f3b135d5e09431402dca5339671533d8c159ae08d8. Synthetic OLiMPiC lines only (8,000 lines, 40,000 steps, target LMX, manifest issue 34, code_commit 4cbe24a5, H100, 1.01 GPU-h).
- Why this one: of the five random starts s0-s4 (train/runs/format2.olimpic8k.lmx.s*, score.olimpic-scanned.tuning.json, OLiMPiC scanned tuning-dev, 1,396 lines), s2 has the lowest OMR-NED: s0 0.3484, s1 0.3469, s2 0.3182, s3 0.3337, s4 0.3410. This is a tuning set, not a sealed set; the five-start spread is 0.03, so s2 is "best" by about one spread.
- Decoding: train/fast_decode.greedy (KV cache), fp32, CPU, MAX_LEN 1512, batches of up to 8 system images per page; image resize as train_smt.load_image (height 256).

## Page to system lines
- Detector: the existing classical detector eval/page_pipeline.detect (rescale to width 1024, deskew, eval/system_cut.systems with CONFIGS[0]) and crop_images (one full-width crop per system, margin of 6 staff spacings above and below). It was written for printed engraved pages (docs/reviews/page_pipeline_20261109.md). NOT the stopgap: no projection splitter was written or used. On the page I looked at with boxes drawn (a 14-system single-staff part page, bsb_mdz) it finds all systems correctly. It also cuts text-only pages wrongly: on one internet_archive page of German text it returned one "system" (a thin strip at the bottom edge). Layout check (page_pipeline.check_layout) is recorded per page but did not remove lines.
- One page crashed the detector (IndexError in eval/system_cut._staff_x, no staff line in the opened image). The row is recorded as a failure with 0 lines; the script catches only this IndexError for detect.
- Pages: 200 (100 bsb_mdz, 100 internet_archive), picked by random.Random(0): for each library, rng.sample of all pool rows with that library and rights containing "creativecommons.org/publicdomain/mark/1.0" (bsb_mdz exact string; internet_archive has it in "licenseurl=http://..." and "licenseurl=https://..." and one "| rights=" variant, all matched by the substring; no slub-oai page drawn because the brief named about 100 + 100). Skipped because the sha file is missing in data/store: 0 of 200.

## Results (data/tmp-pl-sample/work/summary.json, lines.jsonl, decode.N.jsonl)
- Time, 200 pages, 4 processes at once, 8 torch threads each (32 threads in all, CPU load average of the shared host about 45 of 384): median 4.06 s per page over all 200 pages, but 45 of those pages are empty (no music found): over the 155 pages with music the median is 5.26 s and the mean 11.45 s; median 5.26 s and mean 11.45 s (max 61.3 s) over the 155 pages that have at least one system. Detection is 0.03 s median; decoding is almost all of it. Per line: 2.54 s (total 1,776 s of page time over 699 lines). By library, median per page: bsb_mdz 5.03 s, internet_archive 1.90 s (40 of its 100 pages gave 0 lines). One run, no repeat, shared host: the numbers carry that noise.
- Lines: 699 in all (3.5 per page mean, 2 median; 155 pages with lines, 45 with 0 lines: 44 "no_systems" plus the one crash). bsb_mdz 440, internet_archive 259.
- Layout check on pages (page_pipeline.check_layout): 64 of 200 pass; reasons (a page can have several): system_without_barlines 55, staves_per_system_differ 45, gap_between_systems_too_large 49, no_systems 44, detector_crashed 1.
- Filter, in this order (script ops/pl_measure.py, function filt):
  1. decode did not end with <eos> before 1,512 tokens (hit_max_len): 296 lines rejected.
  2. converter of the scoring path: train.lmx_target.lmx_to_musicxml(text, path) with strict=None (LMX_STRICT False, lenient); then music21.converter.parse. 3 lines failed.
  3. length/format rule: the line must give at least firewall.keys.MIN_GRAMS = 20 interval 6-grams (firewall.keys.interval_ngrams(score, SYM_N = 6)); 102 lines rejected as too short to check. I chose this rule; no pseudo-label length filter existed in the repo (train/pdmx_line_filter.py is for PDMX).
  4. leak check: train.select.symbolic_clear(pool, eval_grams) with pool = [{"id", "grams": {"teacher": grams}}] for the 298 lines left, eval_grams = all 3,472 entries of data/firewall/eval_grams.json as tuples, threshold train.select.PSEUDO_LABEL_SYM_THRESHOLD = 0.25 (default of that function). 26 lines rejected (containment >= 0.25 with some eval answer), 272 cleared.
- ACCEPTED: 272 of 699 lines = 38.9% (bsb_mdz 151 of 440, internet_archive 121 of 259). On the 64 layout-passing pages only: 71 of 192 lines = 37.0%.
- Kill rule (accepted share below 2%): not triggered (38.9%). The other kill condition (error above 50% on a 100-line read) is open until the read.
- Of the 400 lines that converted, 369 also convert under strict=True.

## What the outputs look like (my own look, not the error read)
Every line starts with a piano header (clef:G2 staff:1 clef:F4 staff:2) whatever the page holds. 296 of 699 lines (42%) run to the length limit without ending, so the model loops; these are dropped by step 1.
- Page of a single-staff part (bsb_mdz, 14 lines found, all boxes right): output is LMX that parses, with a grand staff, 16th/32nd runs, slurs and accents; the staff in the image is one line of music, so the grand-staff structure is wrong. Plausible-looking tokens, not a reading of the notes.
- Piano page (internet_archive, line 0 of sha 504d0cad...): the crop is a clean two-staff system with five-note groups of fast notes in the right hand and chords in the left. The output is E6 G6 E6 D6 sixteenth groups with beams and slurs and a 4/4 time sign: the right shape and the right register, but wrong tuplets and likely wrong notes. Looks like music, not checked note by note.
- Text page (internet_archive, German text): the detector returned a thin strip at the bottom edge; the model wrote music for it. Garbage. Also in the 100-line sample: sha 0c2219e8a11e2596 line 7 is a 41-pixel sliver of one staff with 5 sparse notes, transcribed as runs of 32nd notes: accepted by the filter, plainly wrong.
So the filter (conversion, 20 grams, leak check) does not test correctness: it passes anything that parses and is long enough. The share of accepted lines that are right is the number the error read gives. The 26 leak rejections (8.7% of the 298 checked) are a count, not a finding: no cause was looked at (T176 will examine it); the 0.7% wrong-flag rate of D 2026-10-13 is a different measurement, on real OMR output of a different model.

## Page draw
The 200 pages (pages.json, random.Random(0)) were drawn from data/pools/scans.jsonl.before-1124 (the old 240,378-row pool; kept, do not delete). The pool list was refreshed at 09:49Z (332,788 rows) after the draw, so rerunning the pick today gives other pages.

## Commands
```
cd /data/nfs/ruggsea/historical-omr
CUDA_VISIBLE_DEVICES= .venv/bin/python ops/pl_measure.py pick
for s in 0 1 2 3; do nohup systemd-run --user --scope -p MemoryMax=24G env CUDA_VISIBLE_DEVICES= .venv-gpu/bin/python ops/pl_measure.py decode $s 4 8 > data/tmp-pl-sample/work/decode.$s.log 2>&1 & done
# shard 3 stopped on the detector crash, was restarted after the IndexError catch (resume skips finished pages)
nohup systemd-run --user --scope -p MemoryMax=24G env CUDA_VISIBLE_DEVICES= .venv/bin/python ops/pl_measure.py filter > data/tmp-pl-sample/work/filter.log 2>&1 &
```
(.venv-gpu is the env with transformers and torch; no GPU was used.) The 100-line sample: random.Random(0).sample of the 272 accepted lines.
VERDICT: FINAL (numbers read from script output; error read by a sonnet agent, coarse; awaits the Manager's cold audit)
