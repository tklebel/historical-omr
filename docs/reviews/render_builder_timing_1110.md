# Render builder timing, 2026-11-10 (ledger T50, SOTA step 2a)

What was run: `ops/render_lines.py --timing 200 --workers 4`, output `data/logs/render_timing_1110.json` (copied below by hand). 200 PDMX scores drawn at random (seed 0) from the 42,409 scores that pass the filter (one PDMX track, licence conflict False, valid, deduplicated arrangement, work key not an eval work or an OLiMPiC tuning/confirm song). Each of the 200 scores was run through BOTH renderers, so the two columns are paired. At most 8 systems per score (evenly spaced), same as the production run. Drop rule: fewer than 29 notes in the system (see below). Unaudited; one run, one sample of 200, so the numbers carry a few percent of sampling noise.

Load: artemis load average was 194 / 187 / 161 (1, 5, 15 min) on 384 cores when the run started, with 4 workers of ours. The seconds below are therefore measured on a busy machine and are likely on the high side.

Note threshold (measured, not chosen): data/datasets/rendered-32k-lmx/note_threshold.json. Notes per line counted in the 14,390 lines of data/datasets/olimpic-synthetic-lmx/train.jsonl (pitch tokens of the ekern; each chord note counts, rests do not): 1st / 5th / 10th percentile / median = 20 / 29 / 35 / 56. Rule: drop a system with fewer than 29 notes; that is 4.58% of the OLiMPiC training lines.

| | MuseScore 3.6.2 | Verovio |
|---|---|---|
| scores with a system layout | 200 of 200 | 198 of 200 (2 measure-count mismatch) |
| systems per laid-out score (mean) | 6.60 (1,319 systems) | 6.03 (1,193 systems) |
| systems processed (cap 8 per score) | 972 | 883 |
| dropped: fewer than 29 notes | 411 (42%) | 323 (37%) |
| dropped: other (kern conversion crash or spine mismatch, LMX token outside the vocabulary, too wide, token outside the kern vocabulary) | 43 (4.4%) | 61 (6.9%) |
| kept lines | 518 (2.59 per score) | 499 (2.50 per score) |
| seconds per score | 1.80 | 0.43 |
| seconds per system processed | 0.370 | 0.098 |
| seconds per kept line | 0.695 | 0.174 |
| of which layout / labels / images (s over 200 scores) | 292 / 14 / 51 | 18 / 12 / 55 |
| layout failures per score (MuseScore: 1 staff lines not whole staves, 1 ambiguous system gaps) | 2 of 200 (1%) | 2 of 200 (1%) |

MuseScore time is almost all the application start and page layout (292 of 360 s). Kern conversion crashes of musicxml2hum (signal 6 or 11, shimmed to a plain exit) were 5 systems of MuseScore and 11 of Verovio.

CPU estimate (mean of the two renderers, 0.435 s per kept line, one CPU, busy machine): 128,000 lines = 15.5 CPU-hours (about 2 h wall at 8 workers); 512,000 lines = 62 CPU-hours (about 8 h wall at 8 workers). Add about 1 minute per 1,500 scores for extracting members from mxl.tar.gz. 32,000 lines = 3.9 CPU-hours.

What does not fit: at 2.5 kept lines per score the 42,409 one-track scores give about 106,000 lines before the OLiMPiC-overlap and line leak checks. 128,000 lines needs about 51,000 scores, so it already exceeds the pool; 512,000 needs 205,000. To reach those sizes the filter must open to scores with 2 to 4 PDMX tracks (10,958 / 3,936 / 7,655 deduplicated scores; their lines have no LMX when they have more than one part, so they would count only for kern targets), drop the deduplication (182,845 valid one-track scores instead of 42,409), or raise the 8-systems-per-score cap. That decision is not taken here.

LMX limits found: only one part with up to 3 staves has LMX (the vocabulary has no staff:4 and no part marker); clef tokens such as PERCUSSION2 or TAB5 and time signatures with more than 16 beats are outside vocab_lmx.json and those systems are dropped and counted.
