VERDICT: CLEAN NUMBER IS 0.3520 (n=1, all 1,396 tuning lines); the 0.1737 number is not clean. No claim.

# homr transformer retrained by us, epoch 12 of 35: full-test numbers (T210, 2026-11-29)

Test: OLiMPiC scanned, tuning part, 1,396 piano lines, OMR-NED (lower is better), scoring-code hash 47ede4e5f495926e. Every number is one scored run (n=1). Run on artemis CPU, no GPU; decode scripts data/homr_clean/stage1/, ledger rows in data/eval/tuning_ledger.jsonl.

| what was decoded | model name in the ledger | lines | OMR-NED | n | lines replaced by the placeholder |
|---|---|---|---|---|---|
| epoch 12 transformer + released staff nets (segmentation, vertical and horizontal staff-relation nets of homr 0.7.1) | homr-clean-s1-e12-full | 1,396 | 0.1737 (95% interval 0.1449 to 0.2032) | 1 | 1 |
| epoch 12 transformer + our clean nets (segmentation net and both staff-relation nets trained by us on data without our test songs) = the fully clean number | homr-clean-s1-e12-cleannets-full | 1,396 | 0.3520 (0.3195 to 0.3825) | 1 | 13 |
| epoch 6 transformer + released nets (earlier number) | homr-clean-s1-e6-full | 1,396 | 0.2159 | 1 | |
| epoch 12 transformer + released nets, first 200 lines only | homr-clean-s1-e12-n200 | 200 | 0.1045 | 1 | 0 |
| homr 0.7.1 as released (the bar) | | 1,396 | 0.2016 | 1 | |

## What this says
- Transformer: from epoch 6 to epoch 12 with the same released nets the score went from 0.2159 to 0.1737 (both n=1). More epochs help the transformer.
- Nets: replacing the released staff nets by our clean ones raises the score from 0.1737 to 0.3520, and 13 lines fail instead of 1. Our clean nets are far worse than the released ones in this pipeline (same transformer, same lines). I did not find out why: not checked whether the exported ONNX graphs, the training length (relation nets 5 and 8 epochs, segmentation net as in docs/reviews/homr_clean_confidence_1125.md) or the pair data cause it. The ONNX export of both relation nets equals their .pth on 100 pairs each (T210 note, 11-29 01:20Z), so the export is not the cause for those two.
- The only fully clean number we have is 0.3520. The 0.1737 number uses released staff nets whose training data we did not check for our test songs, so it is not clean (README: "not fully clean"). It must never be shown as clean, and neither number is a claim against homr 0.7.1 (0.2016, n=1): 0.1737 is 0.028 under it but one run, and not clean.
- The 200-line number 0.1045 is on an easy subset (homr 0.7.1 on those lines: 0.1895). Not comparable to the 1,396-line numbers.

## Hand-over checks of the training chain (written before the hand-over, measured)
(a) 228994 resumed at step 77,880, the newest checkpoint of 228993; (b) the loss log has no gap or repeat; (c) epoch_12.pt md5 18b5ef9f12fcbe72286ffd0a671e1af8 equal on Linz and artemis. About 6,400 steps (77,881 to 84,302) were trained twice by design.

## Open
Why the clean nets fail (row to be written for the team); epoch 12 is 12 of 35 planned epochs, the run was stopped there; more starts for the 0.1737 and 0.3520 rows (one start each).
