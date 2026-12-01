# E11c: fully clean 7-system pool (homr e12 with clean nets instead of released nets)

Written before any E11c compute. Repo docs (main_numbers.tsv, #49): homr-clean-s1-e12-full (used in E11) is "not fully clean":
its transformer was retrained without our test works, but its released staff/segmentation nets were not checked. The only fully
clean homr is homr-clean-s1-e12-cleannets-full (tuning 0.3520; predictions in runs/homr-dec/epoch_12cleannets_18b5ef9f.n1396).
E11 (5 beams + hero1 + homr e12 released nets) gave salt mean ~0.093; ablation: 5 + homr ~0.0935, 5 + hero1 ~0.1088.

## Hypothesis (falsifiable)
The fully clean 7-system pool (five beams + hero1 greedy + homr e12 clean nets) reranker beats its own medoid (#156 rule over the
7 anchors; ties mv_s1, mv_s0, rc_s0, rc_s1, rc_s2, hero1, homrclean) by more than 0.005 on the tuning salt mean (same rules as E11),
and is reported against the clean 6-system pool (5 + hero1) to show whether the clean homr still adds diversity.

## Procedure
Exactly E11's pipeline for the new extra (pinned-score its MusicXML and reproduce the stored per-line results; linearise to LMX;
pinned distances to all pool candidates and to hero1; forced log-probs under the five models on one free lab GPU, claimed).
Tuning only, song CV salts p1/p1b/p1c.

## Cost
As E11 (minutes of CPU, a few GPU minutes).
