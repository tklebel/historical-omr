# Page cutter: Legato 2 system detector against the homr staff finder (2026-12-01)

Stamp: 2026-12-01 about 12:55Z. Ruggero's question: could the Legato segmenter cut the page-level sets better than homr, and what do we ship.
Files: `ops/legato_cutter.py` (runs the detector, writes systems.json in the page reader's format), `ops/cutter_compare.py`, per-page outputs in `docs/reviews/page_cutter_1201/`.

## 1. Availability
| Item | Status | Source |
|---|---|---|
| Legato 2 detector weights | Released. File `segmenter.pt`, 52,039,186 bytes (sha256 25ffc9df...), in the same repo as the transcriber. Downloaded with our account (gate is automatic now). | https://huggingface.co/guang-yng/legato-2 (the old name guangyangmusic/legato-2 in our registry file is the pre-rename owner; the repo is now guang-yng/legato-2) |
| Legato 2 code | Released, MIT (repo README badge and LICENSE.md). `legato/pipeline.py` runs YOLO with conf 0.7, imgsz 640 and cuts full-width strips. | https://github.com/guang-yng/legato |
| Licence of weights | `segmenter.pt`: AGPL-3.0 (Ultralytics YOLO). `model.safetensors` (transcriber): Llama 3.2 Community License. Our registry file `legato2-model.yaml` still says Apache-2.0 from the old model card and is out of date. | repo LICENSE.md and NOTICE, model info 2026-12-01 |
| homr staff finder (our baseline) | Released, code and nets on PyPI / GitHub (0.7.1). Not re-checked for licence here. | docs/reviews/parse_rate.md |
| Other open system detectors | Not tested. Legato 1 has no detector (strips). Audiveris is rule-based (AGPL-3.0, docs/OPPONENTS_AND_FORMATS.md). I did not look at oemer, the MuSViT layout step or Mozarteum measure detectors: with the Legato 2 detector released there was no reason to. | |

## 2. Cutters measured (detector on CPU, our own run of the released weights)
Truth: SMB dev2 pages have drawn truth boxes (regions with kern, IoU > 0.5, same rule as `page_reader.py boxes`). Lieder and the pool have no truth count; the Lieder pages and the pool disagreements were checked by eye (below).

| Set | Cutter | Pages | Systems found | Truth | Matched | Precision | Recall | Same count | Over / under | Pages with 0 found |
|---|---|---|---|---|---|---|---|---|---|---|
| SMB dev2 pages | homr (boxes padded as the reader crops them) | 221 | 1243 | 1214 | 1207 | 0.971 | 0.994 | 194 | 26 / 1 | 0 |
| SMB dev2 pages | Legato 2 detector, raw boxes | 221 | 1243 | 1214 | 1210 | 0.973 | 0.997 | 192 | 27 / 2 | 0 |
| Lieder camera dev | homr | 24 | 81 | not counted | - | - | - | 24 of 24 same count as Legato | - | 0 |
| Lieder camera dev | Legato 2 | 24 | 81 | not counted | - | - | - | | - | 0 |
| Pool, 200 scans (seed 1201) | homr | 200 | 682 | none | - | - | - | - | - | 61 |
| Pool, 200 scans | Legato 2 | 200 | 635 | none | - | - | - | - | - | 59 |

Source: `docs/reviews/page_cutter_1201/` (`legato_*.systems.json`, `homr_*.systems.json`, `counts_*.json`), script `ops/cutter_compare.py`. The homr SMB and Lieder files are the page-reader worker's (branch exp/page-reader); the homr pool file is demo2's (homr 0.7.1, fp32 net, see parse_rate.md caveat).
- SMB: the two cutters are equal within 3 systems of 1214. Legato's detector is not better on drawn piano pages.
- Lieder: same system count on all 24 pages. The paired boxes overlap with a mean IoU of 0.49 (lowest 0.39) because Legato's boxes are about twice as tall (mean 261 px against 136 px): homr's box is the staff lines only, Legato's includes the space around. I did not count Lieder systems by hand, so "81" is agreement of two cutters, not truth.
- Pool: both find nothing on 52 pages; 70 pages differ in count. 16 pages differ in zero against non-zero. I looked at all 16. Legato found real music that homr missed on 1 page (5 systems of a printed madrigal part). On 3 more Legato boxed chant or early notation (one box covers two staves of square notation). The rest of Legato's 16-page hits are boxes on a title page, a table, a printed text page, a book cover. homr's hits on the same kind of page were text lines, a grey page, or one real system on a page where Legato found nothing. So on pages with no staves both cutters fire. The "49 of 200 no staffs found" is mostly pages with no music (parse_rate.md), and Legato does not repair that.

## 3. Our reader behind the Legato cutter (hero1.mix50.s0 step 96000, greedy, one start, frozen scorer, tuning tier)
| Set | homr cutter | Legato 2 cutter, reader's usual margins | Legato 2 cutter, tight crop (box + 12 px) |
|---|---|---|---|
| Lieder dev 24 pages | 0.1117 | 0.1725 (CI 0.145 to 0.182) | 0.1457 (CI 0.086 to 0.164) |

Results: `data/eval/results/hero1.mix50.s0.step096000.legato2seg.pr/` and `...legato2seg-tightcrop.pr/` (homr number: DECISIONS.md, `hero1.mix50.s0.step096000.pr`). One start, 24 pages, so differences of 0.03 are inside the interval of homr (0.074 to 0.134 from the Lieder note), but both Legato runs are worse in the point estimate. Cause not proven: the reader was calibrated on homr crops (3 line-spacings above and below the staff); Legato boxes are taller, and the staff-spacing needed for the margin is my own estimate from a row profile. The tight-crop run removes most of that and still does not reach homr.
Pool parse rate behind the Legato cutter: 141 of 200 pages joined (homr 139 with systems, 136 parsed); 140 of the 141 joined files load in music21, 1 does not. 635 systems read, 1 not convertible. Not comparable as quality: the extra pages are the covers and text pages above.
Not done: SMB page scoring behind the Legato cutter (boxes equal, no reason to expect a change), GPU speed of the detector (only CPU measured: 0.29 s per Lieder page, 0.11 s per pool page, mean over 24 and 200 pages from the `sec` field; homr time per page not measured here).

## 4. What we could ship
The Legato 2 detector is a 52 MB YOLOv8-m checkpoint that runs on CPU in about 0.1 to 0.3 s per page, so size and speed are fine. The blocker is the licence: AGPL-3.0 for the weights and for Ultralytics. Shipping it with a model of ours means offering our combined source under AGPL terms, or telling users to download it themselves; Ruggero's 2026-10-11 ruling covers research evaluation only. homr's licence was not checked here. On the evidence of this run the detector gives no gain over homr on drawn pages (equal) and a worse score behind our reader on Lieder, so there is no reason to switch. A page-level release package would hold: the line reader weights, a cutter (homr as now, with its licence checked, or a detector we train ourselves on the SMB and Lieder region boxes), the crop and margin settings, the join step, and a "no music on this page" check, because every cutter tested fires on covers and text pages. Failure modes seen: Legato 2 boxes on covers, tables and text; homr boxes on text lines; both mishandle chant and early notation; homr misses printed madrigal parts.

VERDICT: The Legato 2 detector is released (code MIT, weights AGPL-3.0) but it matches homr on SMB pages (1243 systems each, 0.971 against 0.973 precision) and scores worse behind our reader on Lieder dev (0.1457 to 0.1725 against 0.1117), so keep homr as the cutter.
