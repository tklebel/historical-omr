# E6 verdict (prereg PREREG/20261201T0326Z-e6-crosssystem-evidence.md; ledgered 03:24:56Z)

**Not run on B (kill criterion met on A).** Under recipe "E1 (homr) or E2 (round C, MuSViT) plus candidate durations taken
from the other systems' outputs for the same pitch-aligned notes, cost c_ev / (number of systems agreeing)", on development
half A (769 lines) no family reached a mean gain of 0.002 vs its matched E1/E2 output for any c_ev in {0.5, 1, 2, 4}:
best homr -0.00147 (c_ev 2, n=1), round C -0.00012 (c_ev 1, n=3, signs mixed), MuSViT +0.00010 at best (n=2). Table in
results.md. Cost: CPU only, ~10 min.
This does not show: that cross-system combination is useless (line-level consensus/medoid work, other projects); only that,
inside the per-bar solver, other systems' durations add nothing beyond homr's own probabilities (E1) and homr's durations
(E2). Likely reason: the bars the solvers still get wrong are mostly ones where the systems share the misreading
(unmarked tuplets) or where pitch alignment is unreliable.
