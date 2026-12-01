# PREREG: idea 1 (bar-local constrained re-decoding) transferred to MuSViT 40k

**Hypothesis.** The unchanged idea-1 method (scripts/bar_redecode.py W=64 K=16, selection by own-model full-line delta, T fixed at 20 =
the value chosen on SMB for round C; NOT re-chosen) applied to the #53 picks of the MuSViT 40k fine-tuned checkpoints s0 and s1
lowers pooled OMR-NED on OLiMPiC scanned tuning by more than 0.005 vs their #53 samebars rerank (n=2; baseline reproduced from the
stored n-best: tuning 0.1968 / 0.1561, SMB 0.1262 / 0.1126).
**Checks:** both starts lower, song-bootstrap CI of the mean excludes zero, lines without tuplets not worse; SMB reported at T=20 and the
full T curve shown for both sets (curve = descriptive).
**Cost:** ~1,000 target lines x 2 models, ~30 GPU-min (freja GPU 0), ~10 CPU-min scoring.
**Scripts:** P2_MUSVIT=1 bar_redecode.py <set> m0|m1 ...; analysis P2_RUNS=m0,m1 P2_TFIX=20 analyze_redecode.py musvit_redecode.
