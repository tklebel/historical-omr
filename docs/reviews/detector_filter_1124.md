# Detector filter on the T163 pages (T177, 2026-11-24)

## Rule (written before it was applied to the 699 lines)
Keep a detected system crop only if both hold:
1. The detector found exactly 2 staves in it (`n_staves` = 2, field recorded by ops/pl_measure.py decode from `det["systems"][k]["n_staves"]`). Reason: the reader writes piano grand staves only.
2. Crop aspect ratio width/height lies in 2.5 to 6.5. Crops are stored at width 1024, so this is 1024/height of the crop in pixels (height 158 to 410 px).

How the aspect range was chosen:
- Real piano system crops: OLiMPiC scanned, tuning tier only (1396 of 2472 manifest rows, data/eval/olimpic-scanned/manifest.jsonl, image width/height). Min 2.56, 1st percentile 2.99, median 3.84, 99th percentile 5.03, max 5.85.
- The 9 sample lines the read judged plausible (docs/reviews/pseudo_label_sample_read_1124.md): 2.83 to 6.13. The 3 'cannot judge' crops are 9.3 to 11.9 (top cut off), and the read's wrong-because-sliver crops (lines 3, 30, 85 and similar) are 10 to 25; text strips and one-staff strips are 8 to 25.
- Lower bound 2.5: just under the OLiMPiC minimum (2.56). Upper bound 6.5: just above the largest plausible sample crop (6.13) and the OLiMPiC maximum (5.85). The rule was set once, before the 699 lines were counted; no tuning on the result.

No change was made to the detector or the code in eval/. The staff count is the one the detector already stored; aspect is computed from the stored crop size.

## Result (ops/detector_filter.py, run 2026-11-24 10:58 UTC under systemd-run MemoryMax=24G; numbers printed by the script)
All 699 lines (200 pages, decode.*.jsonl and lines.jsonl):
- Kept: 55. Removed: 644.
- Removed by reason, each line counted once: both rules fail 468; staff count only (aspect in range) 133; aspect ratio only (2 staves) 43. Staff count fails in 601 lines (468+133), aspect fails in 511 lines (468+43).
- Detector staff counts over the 699 lines: 1 staff 496, 2 staves 98, 3 or more 105.
- Of the 272 lines T163 accepted: 48 kept. Kept lines by T163 stage: accepted 48, too_few_grams 5, leak 1, hit_max_len 1.

The 100 sample lines (all T163-accepted), against the read verdicts:
- Wrong (88): removed 74, kept 14.
- Plausible (9): removed 0, kept 9.
- Cannot judge (3): removed 3 (top of the staff cut off, aspect 9 to 12, detector found 1 staff).
- Sample lines kept: 23. Plausible among them: 9 of 23 (39 percent). Before the filter: 9 of 100. Wrong among the kept 23: 14 (61 percent).
- The 14 kept wrong sample lines (by the read's table): 10 have 2 staves in the image but wrong key, clef or notes (lines 17, 31, 35, 46, 55, 60, 74, 78, 88, 96); 4 are not 2-staff piano systems although the detector counted 2 (line 21 chant, 57 margin strip with title, 81 one staff under cover text, 84 three or more staves).

## Caveats
- Optimistic: the aspect range was set from the same 100 sample lines it is scored on (together with OLiMPiC tuning crops). The 9 plausible lines sit inside the range by construction of the upper bound. The staff-count rule uses no sample information.
- The read was a coarse model read, one look, not a person (see the read's own limits). "Plausible" is not "correct". The 9 of 23 is a lower bound on nothing: kept lines judged wrong stay wrong, and plausible ones can still have wrong notes.
- The 100 lines are a sample of accepted lines only; the 699-line counts above have no read behind them. Staff-count of the detector was not checked against the images here; the read shows it agrees on the 9 plausible ones and sees 1 staff on most removed ones.
- The filter keeps 55 of 699 lines (8 percent); even if all kept lines were fine, the yield is small. The 14 kept wrong sample lines show that the filter removes shape errors, not wrong keys or notes.

KEPT: 55 of 699 lines; REMOVED: 644; PLAUSIBLE: 9 of 23 sample lines kept
VERDICT: DRAFT
