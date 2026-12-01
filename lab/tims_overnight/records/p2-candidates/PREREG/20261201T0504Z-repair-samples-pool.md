# PREREG: repair + samples pooled, then the #53 rule (suggested by the lead)

**Hypothesis.** For lines with a target bar, pooling beam 8 + the 32 nucleus samples (work/samples, τ1.0 top-p .95) + the #53 pick
repaired by token repair v1 (results/token_repair at its SMB-chosen T=inf) and applying the frozen #53 samebars rule (bar count of the
beam top-1; highest bar validity, music21 bars as #53, E over the pool; ties by model log-prob) lowers pooled OMR-NED on OLiMPiC tuning by
more than 0.005 vs the #53 rerank (n=3). The repaired line's log-prob is its exact teacher-forced full-line log-prob under its own model.
**Secondary:** (b) the same pool plus the constrained-beam repaired pick (results/three_model_skip, T3=60); (c) each vs samples-only pool
(results/sample_pool) and vs the repaired line alone (paired). Both arms reported (without / with the P7 voice-block reset).
**Metric, margin, baseline, bootstrap, tuplet rule:** as before. Nothing is tuned (no thresholds). Lines without target bars keep the pick.
**Cost:** teacher forcing of ~2k lines per arm on freja GPU 0 (~2 min); scoring cached. Script: scripts/repair_samples_pool.py.
