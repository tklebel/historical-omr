# PREREG: token-level repair of target bars (P2 idea 3)

**Hypothesis.** Replacing each target bar of the #53 pick by the valid small edit of that bar with the best teacher-forced full-line
model log-prob, accepted when the drop is at most T nats (T chosen on SMB dev2 as in the idea-1 prereg), lowers pooled OMR-NED on
OLiMPiC scanned tuning by more than 0.005 vs the #53 samebars rerank (n=3).

**Edits** (scripts/repair_edits.py, no model, no truth): add 3in2 to a run of 3 or 6 same-type notes in one voice segment (+tuplet
start/stop), remove 3in2 from a run of 3, one note (+chord members) to the next longer/shorter type, add/remove a dot, delete one note or
rest; each also with backups recomputed (a backup that returned to the bar start does so again); single edits and pairs of edits on
different notes; only bars that the tracker finds valid; at most 400 per bar. Scoring: scripts/repair_score.py (teacher forcing).
Selection and T grid exactly as PREREG/20261201T0216Z-bar-redecode.md (analysis by scripts/analyze_redecode.py on work/repair).
**Secondary:** pooled candidates of idea 1 + idea 3 (+ idea 2 bar splices if available) under the same rule, T chosen on SMB.
**Metric, margin, baseline, starts, bootstrap, tuplet rule, bar-correctness report:** as the idea-1 prereg.
**Really tested** = all target bars of all 6 runs enumerated (bars without any valid edit counted), all candidates scored.
**Cost.** ~110k teacher-forced lines, ~20 GPU-min. **Kill:** none beyond reporting.
