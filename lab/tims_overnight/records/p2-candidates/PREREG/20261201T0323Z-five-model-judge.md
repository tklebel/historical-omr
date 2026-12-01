# PREREG: five-model judging of the constrained-beam candidates (round C + MuSViT 40k as judges)

**Hypothesis.** Choosing each target bar's constrained-beam candidate (work/redecode, round C, beam-8 #53 picks) by the SUM of
full-line log-prob deltas under five checkpoints (round C s0, s1, s2 + MuSViT 40k s0, s1; a different encoder, so less shared error),
with the skip rule and T5 chosen on SMB (grid 0, 2.5, 5, 10, 15, 25, 40, 60, 100, inf), lowers pooled OMR-NED on OLiMPiC tuning vs
the three-model + skip selection (paired, n=3; claim only if all starts agree and the CI excludes zero) and vs #53 by > 0.005 (primary).
**Cost:** ~45k candidates x 2 MuSViT models teacher-forced on freja GPU 0 (~15 min, after the beam-32 stack), ~10 CPU-min.
**Kill:** not started if the beam-32 stack is not done by 05:20Z (GPU window ends 06:00Z).
