# Stage 2 smoke: first run that trains on a converted source

Written 2026-11-07T13:05:24Z, before any run of this arm exists. Issue #34. DECISIONS D-2026-11-07-f (Manager 2026-11-07: a small run on a real source ahead of the start-point table).

## Question
Does adding 2,000 Verovio-rendered lines from abc.sourceforge.net-b3af50ff (leak-cleared, in_dataset, built by train/build_source_lines.py, 1 staff, kern targets) to the 8,000 OLiMPiC lines change OMR-NED on the 1,396 OLiMPiC scanned tuning-dev lines? This is a no-harm check and the first time pages of a converted source reach a training file; it is not a table cell of the format or start-point comparison.

## Runs (3)
S-abc: SMT from scratch, --recipe olimpic-synthetic-norm:0.8,src-abc.sourceforge.net-b3af50ff:0.2 --lines 10000 --target kern, 40,000 steps x 16, constant lr 1e-4, seeds 0,1,2. Same recipe as format2.olimpic8k.kern (n=3) otherwise.

## Input audit
Rows of the source: 20 rendered images read 11-07 by the builder worker (5 opened: single treble system, correct key and meter); the full build is read again before submit (20 more images). Source images are synthetic renderings, as OLiMPiC. Leak exclusions: leak_check.json of the source (0 excluded, 0 work-key matches) and the eval work keys; build_report.json lists them.

## Read-out (fixed now)
Mean and sd over 3 seeds, NED (down is better), failed lines, in results/stage2_format_table.md next to the kern row.
- Mean S-abc at most baseline mean + larger sd: no harm; the source can go into the start-point rows.
- Above that: look at the lines (targets, widths) before any other source is added.
Kill: a seed with NED above 0.9 after the run, or more than 5 percent of decoded lines failing to convert.
