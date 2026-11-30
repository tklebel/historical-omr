# Audits

This file summarises cold audits of numbers in the README and the slides. A cold audit is done by a second Claude (here on the sonnet model) that has not worked on the project: it recomputes each number from the raw outputs with its own code and tries to find defects. The full audit records are kept by the project manager outside this repository; this file is the summary. Numbers not listed here are "not audited".

## Audit of 2026-11-30: opponent scores and data counts

Result: every score recomputes; one count derivation was wrong and is fixed. Verdict per item:

| item | verdict |
|---|---|
| Audiveris 5.9.0, 0.7315 (ci 0.703 to 0.759; 1,089 lines scored, 307 counted as 1.0) | pass, wording fixed |
| Transcoda 59M, 0.4991 (ci 0.442 to 0.551; 4 conversion failures counted as 1.0) | pass |
| Zeus, 0.2494 lenient conversion | pass, hash and failure handling now stated |
| homr 0.7.1, 0.2016 (1 of 1,396 images crashed, counted as 1.0) | pass |
| PDMX scores without a scan | pass, derivation fixed: 253,619 scores with a file |
| other counts: 332,788 scan rows; 156,290 and 128,571 drawn lines; 14,390; 41,598; 80,002; 1,865; 2,472 = 1,396 + 1,076; 449 patches from 141 pages; sealed sets 909 pages | pass |

### What was recomputed
- Scores: for each model, the sum of edits divided by the sum of symbols over the 1,396 tuning pages, and the 95% interval by resampling songs (2,000 resamples), without using the project scoring code. Stored and recomputed values agree: Audiveris 0.73154, Transcoda 0.49912, Zeus lenient 0.24942, homr 0.20155. All files have the same 1,396 pages, the same ground-truth hash and the same 340,112 ground-truth symbols; scoring fingerprint 47ede4e5 on all four.
- Counts: line counts of the training files and manifests, the number of `.mxl` files in the PDMX download (254,035), rows of the scan list (332,788; no duplicate keys), the leak-check exclusions behind 128,571 (156,290 minus 27,719), the paper textures (449 files, 141 pages).
- Audiveris: 1,396 run rows; 1,089 produced a score file and 307 did not (program crashes: null pointers, array errors, no score created).

### Defects found and fixed
1. "254,035 minus 416 = 253,661" was wrong. 254,035 minus 416 = 253,619 scores with a score file. 253,661 is the pool of rows (254,077 rows of the PDMX table minus 416); 41 of those rows have no score file.
2. The 1.0 counts are the same rule for every model (a missing or empty answer counts as 1.0), but the causes differ: Audiveris crashed on 307 pages (the images were upscaled to about 20 million pixels), Transcoda had 4 conversion failures on output that exists, homr crashed on 1 image. Zeus had 7 failures under the strict conversion and none under the lenient one; that rescue was not offered to Transcoda or homr. Treat these rows as comparable only with these caveats.
3. 312 Audiveris pages have exactly 1.0, of which 307 are placeholders (Transcoda: 7 and 4).
4. Zeus: only the lenient file (0.2494) has fingerprint 47ede4e5; the strict 0.2503 is under the old hash 6150e6e2.
5. The scan list has 332,788 rows but 330,536 distinct image hashes (about 330,500 distinct scans).
6. Two numbers exist for usable pdmx-piano lines after the leak checks (79,687 from the line-level count, 75,136 in SIZE.json); not reconciled.

### Not verified
- Whether the opponents were run with their best settings (only that the files are consistent and each run is one pass).
- The individual causes of Transcoda's 4 failures, the scorer itself and its pinned version.
- The confirm part and the sealed sets (not opened; only file line counts were read).
- The contents of the 23 smaller drawn sets, the manifests, the paper texture images and their provenance.
- That the old scans have no digital score (this is a label of intent from the source libraries, not a measured match), and that the 253,619 scores truly have no scan.
- That the Zeus outputs are the authors' unmodified model.
- The split of the old scan rows by library (Bavarian State Library 120,213; Internet Archive 120,750; Moravian Library 91,520; SLUB 305) and the 4,866 line difference for pdmx-piano (80,002 against 75,136).

Added after a later review of this audit: the Audiveris input preprocessing (72 DPI assumed, images upscaled to about 20 million pixels) was a project choice and was not checked against tuning results; on the 1,084 Audiveris pages that are not placeholders the pooled score is 0.682 (the auditor's own split, not the harness number).

## Audit of 2026-11-30: all other ledger runs (cold, sonnet)

Verdict: pass with fixes. 26 of 26 ledger lines recompute from the per-page numbers, and 23 of 23 saved predictions rescore with the pinned scorer with a difference of 0.0. Same 1,396 test lines and fingerprint 47ede4e5 on every line; no leak found at song level for the SMT runs (0 of 8,000 control lines carry a tuning song); no result silently dropped. Round C holds: 0.1967, 0.1998, 0.2164, mean 0.2043; the choice of the reading rule was committed before the first job started; paired bootstrap of each round C run against homr 0.7.1 crosses zero (-0.0049, -0.0018, +0.0149), so no model of ours is shown to beat homr.

Defects found and what was done (details in `docs/RESULTS_AND_RUNBOOK.md`):
1. homr contamination was understated. homr 0.7.1 and its released staff nets were trained on OpenScore Lieder, and all 100 tuning songs are OpenScore Lieder works. The bar 0.2016 and the 0.1737 row are probably not held out. The README now says so; homr is listed with the rows that do not count, and it stays the bar of the win rule.
2. The clean-PDMX row pooled three recipes. Now shown per size: 8,000 lines 0.8232 (n=3), 16,000 lines 0.7802 (n=3), 32,000 lines 0.7747 (n=2).
3. The 16,000-line selection of round C does not reproduce locally (the drawn lines and their leak check are on the cluster). The README says the leak check of the 8,000 drawn lines is not reproduced here.
4. The third 32,000-line start has a checkpoint here (old-hash score 0.7738, not rescored); the row text said it had none.
5. 0.3520 (homr transformer with our own retrained staff nets) is one run with cause unknown (13 failed lines against 1); a fault in our chain is as likely as a property of homr.
6. Stale text about round C jobs running was updated.
7. The continuation of the homr transformer from epoch 6 to 12 was chosen after reading the epoch-6 score on 200 tuning lines, so it is a tuning-set choice.
8. Minor: three older ledger lines (bench-dec3) point to result files that do not exist; a confirm-tier score file from October exists in one run folder and was not opened.

Not verified: the GPU decode and token-to-MusicXML conversion (saved MusicXML was rescored); the Linz-side drawn lines and their leak check; overlap beyond song-id level; the training data of the released and clean homr nets beyond what our documents say; ledger lines 1 to 79 beyond existence and page sums; the sealed sets and the confirm tier (not opened); that greedy decoding was used (inferred from the file name).

## Earlier audit: SMT tables (2026-11-28)
The SMT damage and no-damage rows (0.2344 and 0.2566, n=3 each) were audited on 2026-11-28 with reservations; see `docs/reviews/tuning_table_audit_20261111.md`.
