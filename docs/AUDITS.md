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

## Earlier audit: SMT tables (2026-11-28)
The SMT damage and no-damage rows (0.2344 and 0.2566, n=3 each) were audited on 2026-11-28 with reservations; see `docs/reviews/tuning_table_audit_20261111.md`.
