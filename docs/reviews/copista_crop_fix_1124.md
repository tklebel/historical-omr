COPISTA: baseline 0.2841; extra-part lines 223 carry 83,825 of 188,418 edits; dropextra 0.2085; crop 0.2459 (n=1 each)

Task T193 (tag COPCROP). OLiMPiC scanned TUNING-dev, 1,396 lines, frozen harness (hash 47ede4e5f495926e), copista-28m 1.3.4. Each variant is one run (n=1); CI = harness 95% interval over songs.

## 1. Check of the helper's numbers (MEASURED, from data/eval/results/copista-28m-1.3.4/olimpic-scanned.tuning.json 'pages' + parts counted in data/runs/copista-28m-1.3.4/olimpic-scanned.tuning/*.musicxml)
Harness ratio = sum(ed) / sum(numsyms) (eval/harness.py:_ned, numsyms = symbols in both scores). Pooled baseline reproduces: 188,418 / 663,168 = 0.2841.
Parts per line: 1 part 1,169; 2 parts 202; 3 parts 20; 4 parts 1; no/empty output 4. Ground truth is 1 piano part with 2 staves.
| group | lines | edits | numsyms | OMR-NED |
|---|---|---|---|---|
| all | 1,396 | 188,418 | 663,168 | 0.2841 |
| extra part (>= 2 parts) | 223 | 83,825 | 111,325 | 0.7530 |
| others | 1,173 | 104,593 | 551,843 | 0.1895 |
Helper: 178 lines / 79,352 edits / others 1,218 lines at 0.190. Held: total edits 188,418; "others" ratio about 0.19 (0.1895). Did not hold exactly: 178 lines and 79,352 edits (I get 223 and 83,825 with >= 2 parts; 198 lines and 71,768 edits if a part counts only when it has a pitched note). I could not find a definition that gives 178. The claim that a few lines carry a large share of edits holds: 223 lines (16%) carry 44.5% of edits, at NED 0.75.
Of the 223, 70 are two single-staff parts (G part + F part, a split of the piano pair, not a voice staff) and 153 have an extra part before or around the 2-staff part.

## 2. Variant B, dropextra (MEASURED)
ops/copcrop_dropextra.py: keep only the part that has 2 staves (last one if several); if none, keep the last two parts. 153 files changed, 70 two-part files left as they are. Output data/runs/copista-28m-1.3.4/olimpic-scanned.tuning.dropextra/.
Score copista-28m-dropextra: OMR-NED 0.2085, CI [0.1767, 0.2402], n=1, 2 placeholders. Edits 137,080 / numsyms 657,516. On the 223 extra-part lines: edits 83,825 -> 32,487.
Caveat: this uses the model output to choose what to drop (post-processing, no image information), so it is a diagnostic of how much the extra part costs, as well as a usable fix.

## 3. Variant A, crop (MEASURED)
ops/copcrop_crop.py: classical system detector (eval/page_pipeline.detect, system_cut.staves); where the last system has 3 or more staves, the image is deskewed at full resolution and cut to the two bottom staves (3 staff spaces above the treble staff but not past the middle of the gap to the staff above, 6 spaces below the bass staff). 95 of 1,396 images were cropped (1,093 were detected with 2 staves, 205 with 1, 3 with none). Copista re-run on the 95 crops only (ops/copcrop_run.py, 8 workers, cores 232-263, 4 threads each, all 95 returned MusicXML); the other 1,301 lines reuse the baseline copista output, since their input image is the same. Output data/runs/copista-28m-crop/olimpic-scanned.tuning/.
Score copista-28m-crop: OMR-NED 0.2459, CI [0.2085, 0.2812], n=1, 1 placeholder. Edits 162,695 / numsyms 661,513.
On the 95 cropped lines: edits 31,942 -> 6,219 (NED 0.690 -> 0.139). Cropping removed the extra part on 60 of the 95 that had >= 2 parts (edits on those 60: 28,263 -> 3,763).
Not covered: 163 baseline extra-part lines were detected with 1 or 2 staves, so the cut-off voice staff (too few visible lines to count as a staff) stays in the image; this is why crop (0.2459) is above dropextra (0.2085). I did not try a blind trim of the top of all 2-staff images (risk: cuts high notes and ledger lines), nor crop + dropextra together.

## Not done / limits
- Ledger: both scores were appended to data/eval/tuning_ledger.jsonl by ops/score_tuning_musicxml.py (k grows by 2, D-2026-11-11-k). No sealed tier opened.
- n=1 each, differences between variants on the same lines are paired, but the CI is the harness song bootstrap on the whole set; the baseline CI [0.2412, 0.3251] overlaps both variants.
- INFERRED: the gain of dropextra equals the upper bound of what removing an extra part gives; a better detector could bring crop towards it.
- Scratch: data/tmp_copcrop/imgs (crops + crop_log.json), data/runs/copista-28m-crop-raw (raw output on the 95 crops), logs/copcrop_*.log.
