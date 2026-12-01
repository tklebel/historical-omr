# PREREG: wider bar-local constrained beam (W=128, K=32) with three-model selection

**Hypothesis.** Re-running idea 1 with a wider local beam (W=128) and more kept valid bars (K=32), all else equal (same targets,
tracker, pruning, splice), then three-model selection (sum of the three round C checkpoints' full-line deltas; T3 grid as before,
chosen on SMB) and the skip rule, lowers pooled OMR-NED on OLiMPiC tuning vs the same pipeline with W=64/K=16 (paired, n=3;
secondary claim only if the CI excludes zero and all starts agree) and vs #53 by more than 0.005 (primary).
This is a wider *bar-local, length-constrained* beam on target bars only, not the plain wider line beam of #161.
**Also reported:** share of target bars with any rhythm-right candidate (W=64 vs W=128).
**Cost:** ~1 GPU-h on freja GPU 0 (decode) + ~10 GPU-min scoring; ~15 CPU-min. **Kill:** stop at 05:50Z if not finished (lab-server
GPU window) and report as not run / partial.
