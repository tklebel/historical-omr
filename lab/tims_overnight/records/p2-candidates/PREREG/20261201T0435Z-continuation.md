# PREREG: constrained bar + free re-decoding of the rest of the line (the brief's full idea 1)

**Hypothesis.** Sequential processing as in PREREG/*-sequential.md, but after each constrained bar the rest of the line is re-decoded
freely (greedy from the bar's closing token; top C=4 valid bars by bar-local log-prob each continued; best by teacher-forced full-line
log-prob; accepted if >= current - 20), then the next invalid bars of the NEW line are treated, lowers pooled OMR-NED on OLiMPiC tuning
vs the splice-sequential variant (results/sequential; paired, n=3; claim only if all starts agree and the CI excludes zero) and vs #53 by
more than 0.005 (primary). Script scripts/bar_redecode_cont.py (W=64, K=16, C=4, T=20); same analysis as the sequential variant.
**Cost:** ~30 GPU-min (freja GPU 0). **Kill:** stop at 05:50Z, report partial as Not run.
