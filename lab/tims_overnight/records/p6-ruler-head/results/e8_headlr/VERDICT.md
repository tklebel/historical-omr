# E8 verdict: ruler aux loss with the head at lr 1e-3, 4 new starts (E1 follow-up)

**Invalid (by the prereg's own check) and negative.** Recipe: E1's (round C data and code, 40k steps from scratch, #153 padding),
with the head as a second AdamW group at lr 1e-3 in both arms; ruler = CE + 0.05 * L1(x) with gradient into the trunk vs ctrl = head
on detached states; starts 2-5 on MUSICA Linz (one full node, 2 runs per H100); greedy decodes.
Tuning: ruler 0.4670 / 0.3793 / 0.5146 / 0.4424 vs ctrl 0.4065 / 0.5185 / 0.4037 / 0.4348 (n=4): mean difference **+0.0100**
(ruler worse), song-bootstrap interval [-0.0035, +0.0234], starts disagree; margin 0.005 not met. With P7's voice-block reset:
+0.0064 [-0.0101, +0.0204]. SMB dev2: -0.0018 [-0.0144, +0.0102], starts disagree; with reset -0.0050 [-0.0255, +0.0054].
Numbers: results.md (scripts/analyze_e1.py in E8 mode), reset/reset_arms.md (scripts/reset_arms.py).

Why Invalid: the prereg required the ruler in-training head below 16 px held-out and called >= 32 px Invalid; the heads reach
37.7 / 39.4 / 31.6 / 35.1 px (ctrl 79 / 79 / 55 / 64 px): a tenfold head learning rate did not make the in-training head converge.
Supplementary (refit/refit.md): a head re-fitted on the frozen ruler-hl-s2 trunk reaches 26.9 px vs 32.9 px on ctrl-hl-s2 — the trunk
carries more x, as in E1 (22 vs 34-38 px).

Checks: all 8 runs 40,000 steps, checkpoints md5-checked on pull; ctrl training CE at 10k 0.882-0.892 (E1 ctrl 0.880 / 0.878; #153
0.910 / 0.887); ruler CE +2-4% at 10k (kill rule not met). 4 of 11,168 tuning predictions crash the scorer (music21 inexpressible
duration) and are scored as the harness placeholder (NED 1 for that page), as eval/harness.py does.

Rhythm, specifically: wrong-length bar share and "right pitch, wrong time" cost go both ways across starts (results.md). Edit kinds
(ops.md): whole-bar add/drop errors dominate these 40k models and vary by seed from 0.06 to 0.28 per symbol, which swamps any aux-loss
effect; E1's SMB "fewer whole bars" signal does not replicate here.

Cost: MUSICA one node ~3 h; pippi CPU ~20 min.

This does not show: effects at longer training (E4's fine-tunes of the 256k round C models show a small, consistent SMB gain, none
on tuning), other lambdas, or heads on other layers.
