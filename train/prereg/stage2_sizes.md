*Names a run erased under protocol 14 on 2026-11-29 (see DECISIONS D-2026-11-29-p); dated record, not current state.*

# Stage 2: the four target formats at 2,000 and 14,390 lines

Written 2026-11-07T20:48:18Z, before any run of these arms exists. Issue #34. Manager 2026-11-03 via Ruggero: the format must be decided with robust ablations; plan G10: at least 3 data sizes per arm. The 8,000-line row of each format already exists (results/stage2_format_table.md).

## Question
Does the format ranking found at 8,000 lines (LMX 0.3376 n=5, kern then LMX 0.3615 n=5, kern+sep+LMX 0.3766 n=3, kern 0.4425 n=3) hold at 2,000 and at 14,390 lines (all lines of olimpic-synthetic-norm)?

## Runs (24)
4 formats (kern, lmx, kern-lmx, both) x sizes 2,000 and 14,390 x seeds 0,1,2. SMT from scratch, 40,000 steps x 16, constant lr 1e-4, same recipe and decode as the 8,000-line runs; lines nested (selection seed 0), so 2,000 is inside 8,000 inside 14,390. Vocabularies: kern 226 tokens, both and kern-lmx 407, lmx 184 (D-2026-11-07-k); the 8,000-line rows of kern, both and kern-lmx were trained with 219/400 tokens, the 7 added tokens never occur in OLiMPiC, so the rows are comparable, and the kern row is re-run at 8,000 under 226 (stage2_vocab_baseline).

## Input audit
Same lines, targets, eval set and scorer (eval/harness.py hash a54b911a7e2d358b) as the 8,000-line runs. Lines over 1,512 tokens are dropped as before and counted in each manifest.

## Pre-registered reading
OMR-NED on OLiMPiC scanned tuning-dev (1,396 lines), lower is better, mean and sd over 3 seeds per cell, hardware stated per row (all Linz H100). Per size, LMX is called better than kern when its mean is lower by more than the larger sd of the two. The curve of each format over 2,000 / 8,000 / 14,390 lines goes in one plot. Nothing here is audited until opus-auditor has read it.
Budget: about 1.3 H100-h per run (measured on the three vocabulary runs, 11-07), 24 runs, about 31 H100-h of the 320 GPU-h cap. (STATE said 24 H100-h earlier; that was too low.)
