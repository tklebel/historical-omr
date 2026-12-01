# PREREG: (A) hero1 under the reset's semantics; (B) consensus across starts over repaired hero / reset-semantics lines

**(A) Hypothesis.** hero1.mix50 step 32000 (padded) with P2 run under the reset's semantics (PREREG/20261201T0531Z-reset-semantics.md
applied unchanged to hero: tracker P2_RESET_SEM=1 for targets, constraint and pruning; W=128/K=32; five-model judge hero x3 + MuSViT x2
on direction-stripped lines; skip rule; T5 chosen on SMB in the reset arm) lowers pooled OMR-NED on OLiMPiC tuning in the reset arm by
more than 0.005 vs the padded #53 rerank + reset (0.1894; n=3; primary) and is lower than hero_five_skip in the reset arm (0.1764;
paired, claim only if all starts agree and CI excludes zero). Both arms reported. MUSICA Linz, one full node.
**(B) Hypothesis.** Consensus across the three starts (#53 arm-4 rule, pair distances without reset) recomputed over the repaired lines
lowers pooled NED vs consensus over the #53 picks by more than 0.005 (n=1 systems), for (B1) hero1 with hero_five_skip lines and (B2) round C
with rs_five_skip lines; both arms reported (reset applied to the chosen lines in the reset arm, baseline consensus likewise).
Scripts: scripts/consensus_repair.py (P2_RUNS / P2_INPUTS / P2_TARGET), scripts/reset_report.py. Nothing tuned in (B).
