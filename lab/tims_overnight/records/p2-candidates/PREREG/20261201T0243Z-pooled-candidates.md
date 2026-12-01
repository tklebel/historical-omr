# PREREG: pooled per-bar candidates (P2 ideas 1+2+3)

**Hypothesis.** Pooling, per target bar, the candidates of the bar-local constrained beam (work/redecode), token repair v2
(work/repair_v2) and bar splices from the n=32 samples (work/samplebars, teacher-forced in the pick's context) and taking the candidate
with the best full-line log-prob delta (each delta relative to the original's log-prob computed in the same source run), accepted when
delta >= -T with T chosen on SMB dev2 (grid and tie rule as before), lowers pooled OMR-NED on OLiMPiC tuning by more than 0.005 vs the #53
samebars rerank (n=3). Secondary: the pooled variant minus the best single-source variant (paired, CI, no margin claimed).
Analysis: scripts/analyze_redecode.py pooled "work/redecode/{st}.{r}.sh*.jsonl,work/repair_v2/scored.{st}.{r}.sh*.jsonl,work/samplebars/scored.{st}.{r}.sh*.jsonl".
If the sample bar splices are not scored in time, the pool is ideas 1+3 only (stated in the verdict).
Metric, margin, baseline, starts, bootstrap, tuplet rule, bar-correctness report: as PREREG/20261201T0216Z-bar-redecode.md.
