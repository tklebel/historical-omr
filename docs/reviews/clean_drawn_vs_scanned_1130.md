# Clean drawn pictures against the scans: how much of our error is the scan? (2026-11-30)

Question (Ruggero, hackathon day): has our model ever been scored on perfectly drawn pictures, to see whether its errors come from reading old paper or from somewhere else? Answer before today: no. All 103 rows of the score ledger are on the scanned pictures.

## What was done

OLiMPiC has a clean drawn twin of every scanned test line (same sample id, same true score). A new eval set `olimpic-drawn` was built from them: `data/eval/olimpic-drawn/manifest.jsonl`, 1,392 rows, tier `tuning`, same `page_id`, same `gt` file and same `song` as `olimpic-scanned`; the image is the OLiMPiC synthetic PNG (`data/datasets/olimpic-synthetic/raw/olimpic-1.0-synthetic/samples/<song>/<page>-s<k>.png`). Four tuning lines have no twin on disk (o0467, o0468, o0472, o0473) and are left out. The confirm twins exist (1,076 of 1,076) and were not touched. None of the 1,392 twins is in the 14,390-line OLiMPiC training file (checked by id). The frozen scoring code accepts the set (`eval.harness.load_manifest("olimpic-drawn", "tuning")`, 1,392 rows); the same ground truth in the same tier in two sets is allowed by its rules.

The three round C models (scan damage plus 8,000 rendered lines, 16,000 training lines, 256,000 steps) were decoded on the clean pictures on artemis CPU (all four cards were busy; the repo venv `.venv` has CPU-only torch and no `transformers`, so `.venv-gpu` was used with `CUDA_VISIBLE_DEVICES=`), with the same greedy decoder as the GPU path, then scored with the frozen scoring code (fingerprint 47ede4e5f495926e, 0 placeholders, 0 failed conversions, 0 lines at the token limit):

```
CUDA_VISIBLE_DEVICES= .venv-gpu/bin/python ops/decode_cpu.py train/runs/beat2.agerender.s0 olimpic-drawn tuning 0 64
.venv/bin/python train/predict_smt.py score train/runs/beat2.agerender.s0 olimpic-drawn tuning beat.agerender.drawn 0
# same for train/runs/beat3.agerender.s1 (seed 1) and train/runs/beat3.agerender.s2 (seed 2)
python ops/compare_drawn.py
```

Decoding took about 5 minutes per model on 64 threads. Results: `data/eval/results/beat.agerender.drawn/olimpic-drawn.tuning{,.s1,.s2}.json`.

## Result (OMR-NED, lower is better, n = 1 per start, our run, not audited)

| start | scanned, 1,396 lines (ledger) | scanned, same 1,392 lines | clean drawn, 1,392 lines | gap: scan minus drawn |
|---|---|---|---|---|
| s0 (beat2.agerender.s0) | 0.1967 | 0.1971 | 0.1372 (ci 0.1040 to 0.1699) | +0.0599 |
| s1 (beat3.agerender.s1) | 0.1998 | 0.2004 | 0.1467 (ci 0.1059 to 0.1920) | +0.0537 |
| s2 (beat3.agerender.s2) | 0.2164 | 0.2171 | 0.1540 (ci 0.1126 to 0.1969) | +0.0631 |
| mean | 0.2043 | 0.2049 | 0.1460 | +0.0589 |

The scanned column for the same 1,392 lines is recomputed from the per-page numbers of the ledger result files (sum of edits over sum of symbols of truth and prediction together); the formula reproduces the ledger values 0.1967, 0.1998, 0.2164 on all 1,396 lines exactly.

How to read it:
- About 0.06 of our 0.205 comes from the scan (old paper, ink, print). About 0.146 remains on perfect pictures.
- Of that 0.146, the format floor is 0.0318 (a perfect LMX model, docs/reviews/format_ceilings_1114.md), of which 0.0182 is markings LMX cannot write (dynamics, hairpins, pedal, text: 11,947, 11,862 and 11,868 edits in the three starts, the same on clean and scanned pictures). So about 0.11 is reading and alignment error that has nothing to do with old paper.
- Per length third (mean per-line NED, 3 starts): short lines 0.119 scanned against 0.068 drawn; middle 0.148 against 0.093; long 0.256 against 0.194. The long third stays the worst on clean pictures too.
- Error types summed over the 3 starts, scanned to drawn: wrong note 284,712 to 196,527 (minus 31%); entire measure inserted or deleted 38,415 to 27,178 (minus 29%); wrong tie 2,863 to 979; wrong accidental 2,034 to 678; wrong slur 8,176 to 4,408; wrong direction 27,097 to 27,177 and wrong dynamic 5,119 to 5,075 (unchanged, format). Lines with per-line NED above 0.3: 397 line-starts bad on both pictures, 473 bad on the scan only (of 4,176 line-starts). 285 line-starts are worse on the clean picture by more than 0.05 (not looked at yet).

## What this says for the plan

- Scan realism (better damage, paper textures, pretraining an encoder on real scans) can win at most about 0.06, and only if it removes the whole scan gap.
- Reading and alignment on clean pictures is the larger part (about 0.11): lost measures, rhythm in bars that do not add up, long lines. This agrees with the colleagues' error split of today (rhythm about 40% of the error; beam 8 plus bar-sum reranking 0.1967 to 0.1743 on s0).
- The markings floor (0.018) needs an output format change, not training.

## Limits

- n = 1 per start, three starts; our run, not audited. The clean twins come from the digital edition drawn by the OLiMPiC authors; the scanned test lines are prints of the same lines, so the two columns are the same music, but the drawn pictures use one font and layout.
- The CPU decode uses float32 and the GPU decode may run with bfloat16 autocast when DECODE_BF16 is set; the scanned ledger rows were not re-decoded on CPU, so a small decoder-side difference between the two columns is not excluded. A check (re-decode the scans of 100 lines on CPU and compare token by token) was not run.
- `ops/decode_cpu.py` writes no `EXIT_CODE` line to `decode.log`; the score step's completeness check read the last line of the existing scanned `decode.log` (EXIT_CODE 0) and the row count of the new prediction file (1,392 of 1,392).
- The four lines without a twin are left out of both columns of the comparison; the ledger column is on 1,396.

## What goes wrong on the clean pictures (start 0, word by word against the true LMX)

Page with pictures and five example lines: `docs/reviews/clean_drawn_anatomy_1130.html` (open the file in a browser; built by `ops/anatomy_drawn.py` then `ops/make_anatomy_html.py`). In short: 449 of 1,392 lines are word-for-word identical to the truth; the measure count is right on 1,382 lines; 1.3% of pitch words are replaced. Lines with a tuplet in the truth score 0.227, lines without 0.080 (about 0.03 of that is the format floor). 5,266 of the 15,772 tuplet words in the truth are missing from the output, the single largest error; durations follow (2,721 left out, 1,891 invented), the bar arithmetic drifting after a missed tuplet. So the picture-independent 0.11 is rhythm, mostly unnumbered tuplets, not reading the page.

Correction after looking at the pictures (same day): the tuplet problem is not a clean-picture artefact. Pooled over the 3 starts, lines with tuplets score 0.3731 scanned against 0.2893 clean (314 lines), lines without 0.1356 against 0.0864 (1,078 lines). On the scans the model writes 9,741 of the 15,772 tuplet words, on clean pictures 10,588. One caution: on line o0593 the old print has a "6" over each sextuplet and the clean OLiMPiC drawing prints no number, so some clean-picture tuplet misses are the renderer's and the scan gap on tuplet lines is a lower bound. Whether the edition flags a group as printed without a number does not predict the clean-picture score (0.215 against 0.231). Reading: ordinary lines carry about 0.05 of reading error on a perfect picture and 0.10 on the scan; tuplet lines about 0.26 and 0.34.
