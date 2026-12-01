# Sample: the same 20 scanned piano lines, predictions of hero1.mix50.s0, step 96,000, beam 8 + bar-sum rerank

- `images/`, `gt/`: identical to `../olimpic_scanned_20` and `../olimpic_scanned_20_s2` (every 70th line of the OLiMPiC scanned tuning list by id order, o0000, o0071, o0142 ... o1372; not hand-picked; the file names run o0000, o0071, o0142, o0212, o0287 ... because the list is by position, not by id number).
- `pred/`: what the model hero1.mix50.s0 (start 0 of 3, step 96,000) predicted with beam 8 and the bar-sum rerank (the decode of the talk), MusicXML copied from the full decode on the 1,396 tuning lines, `data/eval/results/hero1.mix50.s0.step96000.beam8rerank`. The LMX-plus to MusicXML converter is outside the frozen scorer hash.
- Score it on a CPU: `python ops/score_sample.py samples/olimpic_scanned_20_mix50`. Output: `OMR-NED 0.0997 on 20 lines`. Per-line figures from the full-run result file: edits 950 over 9,531 symbols, the same 0.0997 (checked 2026-12-01).
- How to read it: 20 lines of OLiMPiC scanned, one model start, one decode run, harness (scoring-code) hash 47ede4e5f495926e, n = 20 lines: a sample, not comparable to the full 1,396-line number (0.1337 for this start with this decode; 0.1566 greedy). Spread across the 20 lines: per-line NED from 0.000 to 0.790, median 0.040; bootstrap 95% interval of the pooled number over the lines 0.040 to 0.191 (10,000 resamples of the lines, seed 0). One line (o0647, 398 edits over 504 symbols) carries 42% of all edits of the sample.
- The model and the rerank rule were chosen while watching the 1,396 development lines these 20 come from: this is a development sample, not a test on fresh data.

Licence and source as in `../olimpic_scanned_20/README.md` (OLiMPiC, CC BY-SA; code MIT).
