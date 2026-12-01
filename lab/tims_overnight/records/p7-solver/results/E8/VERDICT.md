# E8 verdict (prereg PREREG/20261201T0338Z-e8-prior-in-e2.md; ledgered 03:35:00Z)

**Not run on B (kill criterion met on A).** Adding w_prior x (n-gram rhythm prior cost change; prior from OLiMPiC synthetic
train labels) to E2's objective gave, on half A (769 lines, mean of 3 round C starts), at best -0.02038 vs frozen E2's
-0.01960 (w_prior 0.5): gain -0.0008, below the 0.002 needed to run B. The effect grows slowly with the weight
(0.05: -0.0005; 0.5: -0.0008); per-bar precision 0.731-0.735 vs 0.723. Cost: CPU, ~5 min.
This does not show: that a stronger prior (e.g. whole-bar patterns, larger weights, or a learned model of the training bars)
could not help; only that this n-gram prior adds little once homr's durations are available as evidence. Same finding as in
E1 (prior weights 0.05-0.2: no effect on A).
