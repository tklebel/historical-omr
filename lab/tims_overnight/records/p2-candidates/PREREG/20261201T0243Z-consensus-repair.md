# PREREG: P2 repair on top of cross-start consensus

**Hypothesis.** Taking, per line, the consensus start (#53 arm-4 rule over the three #53 picks) and replacing its line by that start's
P2-repaired line (variant (a)) lowers pooled OMR-NED on OLiMPiC scanned tuning by more than 0.005 vs the consensus of the #53 picks
(stored 0.1618; must be reproduced).
**Variant used:** among the analysed P2 variants {token_repair (v1), token_repair_v2, bar_redecode, pooled sources if run}, the one with
the lowest mean SMB dev2 NED at its own SMB-chosen T (chosen on SMB, before running this).
**Secondary:** (b) consensus recomputed over the three repaired lines.
**Metric/scorer:** pooled NED, pinned scorer. **Baseline:** consensus over the #53 picks (reproduce 0.1618 on tuning; SMB computed here).
**n=1** system built from three starts; song bootstrap 2,000 (seed 0); success = mean gain > 0.005 and CI excludes zero and lines
without tuplets not worse (mean > 0.002 with CI above 0 counts as worse). Pair distances: same directed musicdiff as
shared/scripts/consensus_pairs.py (scripts/consensus_repair.py).
**Cost:** ~2×6 pair diffs per line (≈ 28k diffs), ~10 CPU-min. **Kill:** none.
