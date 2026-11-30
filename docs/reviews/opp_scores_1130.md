# Opponents scored on our 1,396 OLiMPiC scanned tuning lines (issue #119)

All rows: our run, not audited; n=1 run; scoring hash 47ede4e5f495926e; the model's own decoder. Written 2026-11-30.

| model | OMR-NED | n | note |
|---|---|---|---|
| Transcoda 59M (`transcoda-59M-zeroshot-v1`) | 0.4991 (ci95 0.442 to 0.551, by song) | 1 | greedy decoding, repetition penalty 1.1, no grammar constraint; built for whole pages, given one line each, so it may be understated; kern converted with hum2xml (960 lines) and converter21 (432 lines); 4 of 1,396 outputs could not be converted and count 1.0; result file data/eval/results/transcoda-59M-zeroshot-v1/olimpic-scanned.tuning.json (checked by hand: n_pages 1396, placeholders 4, hash 47ede4e5f495926e); run folder data/runs/transcoda-59M-tuning/ |
| SMT++ fp-grandstaff | not scored yet (2026-11-30 08:45Z) | | worker still fixing decode.py; 5 of 1,396 lines decoded; will not land in 2 h unless it is fixed (PRAIG/smt-fp-grandstaff, 43 MB, MIT) |
| Audiveris 5.9.0 | 0.7315 (ci95 0.703 to 0.759, by song) | 1 | 1,396 lines run, 1,089 gave a score; 307 placeholders count 1.0; scored with ops/score_tuning_musicxml.py, hash 47ede4e5f495926e |
| Legato | not scored: needs Llama-3.2-11B-Vision, which is withheld in the EU | | |
| Legato 2 | not scored: weights gated, code not public | | |
| rokot-omr-2b | not scored: needs a system detector first | | |

Caveats on Transcoda: `eval/convert_kern.py` raised an unhandled music21 StreamException on the converter21 path; the worker's `convert_score.py` catches it per page and counts those pages as unconvertible (that is the 4 placeholders). `eval/` was not edited.

## Digital scores without scans (T216, 2026-11-30, count n=1)
- 254,035 `.mxl` files in the PDMX download: `tar tzf data/raw/zenodo.org/15571083@r4/mxl.tar.gz | grep -c '\.mxl$'`.
- 253,619 scores with a file = 254,035 files minus 416 scores of test-set works. Our pool `data/pools/pdmx.jsonl` has 253,661 rows (254,077 CSV rows minus 416, `data/pools/pdmx.summary.json`), 41 of them without a score file. Slide 5 shows 253,619.
- Other score sources under `data/converted` are not counted: this is a floor.
- Scans with no digital score: 332,788 pages listed in `data/pools/scans.jsonl` (not all downloaded).

## Data slides 4 to 6 (2026-11-30, counts measured on disk)
Drawn: olimpic-synthetic-lmx 14,390; grandstaff 41,598; rendered-128k-lmx 156,290 (128,571 after leak check); pdmx-piano 80,002 lines; 23 src-* sets 224,859 lines (wc -l train.jsonl). Scores with no scan 253,661 (floor). Scans: 332,788 pages listed; 449 paper patches; SMB 915 + 950 lines; OLiMPiC scanned 2,472 (1,396 + 1,076). Sealed (manifest.jsonl lines, pages): Lieder 64, Quartets 252, Polish 112, MusiCorpus 309, CollabScore 172 = 909.

## Cold-audit fixes (2026-11-30)
- Audiveris: 307 of 1,396 got no answer (program crashed; counted as 1.0). 312 Audiveris pages sit at exactly 1.0, of which 307 are those placeholders. homr had 1 such case, Transcoda 4 converter failures: the cause differs, the scoring rule is the same.
- Zeus: only the lenient file (0.2494) carries fingerprint 47ede4e5; the strict 0.2503 is under the old hash 6150e6e2.
- scans.jsonl: 332,788 rows, 330,536 distinct image hashes. That none has a digital score is not checked.
- pdmx-piano: 80,002 lines in the folder; SIZE.json counts 75,136 as usable after the whole leak chain; not reconciled line by line (difference 4,866).
