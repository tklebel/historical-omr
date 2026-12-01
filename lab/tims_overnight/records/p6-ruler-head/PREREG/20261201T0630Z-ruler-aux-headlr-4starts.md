# P6 E8: ruler aux loss with a converging head, 4 new starts (E1 follow-up)

Written 2026-12-01 ~06:28Z (real UTC), after E1 (Invalid by its own check: in-training heads 38-44 px >= 32 px; tuning -0.0057 with
disagreeing starts; SMB -0.0406 both starts). Chosen after seeing E1's tuning and SMB results.

## Hypothesis (falsifiable)
With the ruler head on its own learning rate (1e-3, ten times the trunk's), the auxiliary L1 loss (weight 0.05, gradient into the trunk)
lowers greedy tuning OMR-NED by more than 0.005 versus the same code with the head on detached states, at 40k steps, in all of 4 starts.

## Arms (matched; only the gradient path differs)
- Code: scripts/train_p6.py (E1 version + P6_HEAD_LR: the head's parameters form a second AdamW group with lr 1e-3; same weight decay),
  round C recipe as E1 (16,000 lines, batch 16, trunk lr 1e-4, height 256, age olimpic 1.0, #153 padding), 40,000 steps.
- ruler: CE + 0.05 * L1 (gradient into the trunk); ctrl: same head and head lr on detached states.
- Starts: seeds 2, 3, 4, 5 per arm (8 runs), on MUSICA Linz (one full node, 2 runs per H100; same env for both arms).
- Decodes: greedy tuning + SMB (decode path of #53/#153).

## Metrics and decision
- Primary: tuning OMR-NED, pinned scorer; mean over the 4 paired starts; gain counts if mean gain > 0.005, all 4 starts same sign,
  song-bootstrap CI (pooled over starts) excludes zero, non-tuplet lines not worse. Both arms of the lead's rule reported: without and
  with P7's voice-block reset (the decision is stated for each).
- Secondary: SMB dev2 (same rule, reported), rhythm (wrong-length bar share; "right pitch, wrong time" cost), held-out x error of the
  in-training heads (scripts/heldout_x.py), training CE.
- Supplementary diagnostic (also for E1): heads re-fitted on the frozen E1 and E8 trunks with the E2 probe recipe (does the trunk carry x).

## Really tested
ruler in-training head held-out < 16 px; ctrl CE within noise of E1's ctrl. If the ruler head is still >= 32 px: Invalid.

## Cost
MUSICA Linz one full node ~3.5 h (8 runs x 40k packed 2 per H100 + greedy decodes); pippi CPU scoring ~10 min.

## Kill
ruler CE more than 30% above ctrl at 10k in all starts: stop and report as harmful.
