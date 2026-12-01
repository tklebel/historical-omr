# PREREG: P2 under the voice-block reset's semantics (integration with P7's reset)

**Motivation.** With P7's reset applied to both arms, P2's gains shrink by ~40% (results/both_arms): the length constraint "fixes"
mis-sized <backup>s by changing durations, which conflicts with the reset (which moves the voice block to the bar start instead).
**Change (only this).** The duration tracker uses the reset's semantics: every <backup> returns the cursor to the bar start
(scripts/lmxtrack.py, P2_RESET_SEM=1). Target bars = bars of the #53 pick invalid under these semantics for which no beam-8 hypothesis
(same bar count) is valid under them; constrained bar beam W=64/K=16 with the same pruning/closure rule under these semantics; five-model
judge (round C s0/s1/s2 + MuSViT 40k s0/s1), skip rule, T5 grid as before, **T5 chosen on SMB in the reset arm**; final outputs
evaluated with the P7 reset (primary arm) and without.
**Hypothesis.** In the reset arm, on OLiMPiC tuning (n=3): (i) vs #53 + reset (0.1654) the gain exceeds 0.005 (primary); (ii) vs the
current five-model + skip pipeline in the reset arm (0.1573) the new one is lower (paired; claim only if all starts agree and CI excludes 0).
**Compute.** MUSICA Linz, one full node (idle queue); ~1 h. Analysis on pippi. Both arms reported.
