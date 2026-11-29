*Names a run erased under protocol 14 on 2026-11-29 (see DECISIONS D-2026-11-29-p); dated record, not current state.*

# Stage 2: kern baseline under the 226-token vocabulary

Written 2026-11-07T19:30:45Z, before any run of this arm exists. Issue #34. DECISIONS D-2026-11-07-k (Manager 2026-11-07: "Rerun the kern baseline with all 3 seeds under the new vocab ... so every Stage 2 cell compares like with like").

## Question
Does appending 7 tokens (C clefs, Gv2, two meters) to the kern vocabulary move the from-scratch kern baseline on OLiMPiC scanned tuning-dev?

## Runs (3)
K-v226: SMT from scratch, --recipe olimpic-synthetic-norm:1 --lines 8000 --target kern, 40,000 steps x 16, constant lr 1e-4, seeds 0,1,2, one Linz H100 each. Identical to format2.olimpic8k.kern except the vocabulary file (226 instead of 219 tokens; old ids unchanged).

## Input audit
Same OLiMPiC lines and targets as the 219-token baseline; none of the 7 new tokens occurs in them (checked by the old-line round trip in ops/extend_vocab_1107.py --check). Eval set, scorer (eval/harness.py hash a54b911a7e2d358b) and decode unchanged.

## Pre-registered reading
Metric OMR-NED, lower is better. The mean of the 3 new seeds is reported next to 0.4425 (n=3, sd 0.0152). If it differs by more than the larger sd, all later Stage 2 cells use the new baseline and the old row is a footnote; if not, both rows are shown and the new one is used for comparison.
Budget: 3 runs, about 1.7 H100-h each (abc smoke measured 1.7 h for 10,000 lines), about 5 H100-h of the 320 GPU-h cap.
