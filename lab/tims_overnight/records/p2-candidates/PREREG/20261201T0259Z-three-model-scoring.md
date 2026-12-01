# PREREG: three-model scoring of the constrained-beam bar candidates (P2, selection)

**Motivation.** Idea 1 generates a valid bar for 93% of target bars and some candidate has the right rhythm about 1.5x as often as
the chosen one: selection limits the gain. Single-model rule variants differ little on SMB (scripts/explore_select.py).
**Hypothesis.** Choosing, per target bar, the constrained-beam candidate (work/redecode, unchanged) with the highest SUM of full-line
log-prob deltas under the three round C checkpoints (s0, s1, s2; each scores the candidate spliced into start r's #53 pick by teacher
forcing), accepted if that sum >= -T3, lowers pooled OMR-NED on OLiMPiC tuning by more than 0.005 vs the #53 samebars rerank (n=3).
T3 grid: 0, 1.5, 3, 6, 9, 15, 24, 36, 60, inf; chosen on SMB dev2 (mean of 3 starts, ties -> smaller).
**Secondary:** three-model minus single-model idea 1 at its own SMB-chosen T (paired, CI; claim only if CI excludes zero).
**Note:** each start now uses all three checkpoints as judges (3x scoring cost); the comparison with the cross-start consensus
(which also uses all three) is in the consensus-repair experiment.
**Metric, margin, baseline, bootstrap, tuplet rule:** as PREREG/20261201T0216Z-bar-redecode.md.
**Cost:** ~45k candidates x 2 extra models teacher-forced, ~15 GPU-min (freja). Scripts: scripts/run_xscore.sh, analysis
scripts/analyze_xscore.py (to be written; reads work/xscore and work/redecode).
