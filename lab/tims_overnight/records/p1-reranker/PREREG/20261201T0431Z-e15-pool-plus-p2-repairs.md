# E15: add P2's repaired lines to the five-system pool

Written before any E15 compute. P2 (p2-candidates) re-decodes invalid bars with a constrained local beam and selects with a
multi-model judge; its selected lines are stored per (set, start, line): round C s0-s2 "five_model_skip" (tuning mean 0.16771)
and MuSViT m0/m1 "musvit_redecode" (0.16522), tuning and SMB. All produced by our own round C / MuSViT models (clean). P2 chose its
threshold T on SMB, so SMB is not fully held out for these candidates (noted; tuning is the decision set).

## Construction
Five extra candidates per line (one per system, P2's repaired line), LMX -> MusicXML with the project converter, pinned-scored
(check: per-start pooled NED must reproduce P2's reported means 0.16771 (round C, mean of 3) and 0.16522 (MuSViT, mean of 2)
exactly to 4 decimals, else stop), bar tables, pinned distances to all pool candidates and among the extras, forced log-probs
under the five models (CPU). E4a feature set over the enlarged pool (anchors: five samebars picks + five P2 lines). E4a procedure,
salts p1/p1b/p1c; SMB trained on all tuning.

## Hypothesis (falsifiable)
E15 beats E4a (same five systems' beams, no P2 lines; tuning salt mean 0.1133) by more than 0.005 on the tuning salt mean, salts
same sign, CI excludes zero for p1, tuplet-free not worse; SMB in the same direction. Also reported vs its own medoid (ten anchors)
and vs P2's consensus over repaired lines (0.1518, beam 8).

## Cost
CPU: ~11.5k conversions + scorings, ~1.6 M pinned comparisons, forced scoring of 5 candidates per line (CPU), LightGBM minutes.
