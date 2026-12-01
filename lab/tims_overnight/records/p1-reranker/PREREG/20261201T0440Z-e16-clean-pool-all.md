# E16: largest clean pool with repaired lines: five beams + P2's five repaired lines + hero1 greedy + homr e12 clean nets

Written before any E16 compute. E11c (5 beams + hero1 + homr clean nets) gave tuning salt mean 0.1047; E15 (5 beams + P2 lines)
gave 0.1074 (passes vs E4a 0.1133). Both additions are clean (our own models; homr with clean nets). No reset (E13/E14 did not
pass their rules). Tuning only (hero1/homr have no complete SMB predictions).

## Construction
Extras: p2rc_s0, p2rc_s1, p2rc_s2, p2mv_s0, p2mv_s1, hero1, homrclean (all already scored, linearised and forced-scored in E11c/E12/
E15; their stored-edit checks passed). Distances recomputed for all seven extras against the pool and among themselves; forced
log-probs merged from the E12 and E15 files (identical per-candidate computations). E4a features and procedure, salts p1/p1b/p1c.

## Hypothesis (falsifiable)
E16 beats E11c (0.1047) by more than 0.005 on the tuning salt mean (same sign over salts, CI excludes zero for p1, tuplet-free
not worse). Also reported vs its own medoid (12 anchors), vs E15 and vs E4a.

## Cost
CPU minutes.
