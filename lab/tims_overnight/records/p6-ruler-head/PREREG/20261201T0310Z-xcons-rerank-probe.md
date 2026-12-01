# P6 E2: x-consistency as a rerank feature on round C n-best (probe ruler head on frozen round C)

Written 2026-12-01 03:10Z, before any compute for this experiment (x targets of extra lines were extracted for E1's held-out check).

## Hypothesis (falsifiable)
Adding an onset-vs-x consistency penalty (from a ruler head trained on frozen round C decoder states) to the #53 bar-sum
"samebars" rerank of round C beam-8 n-best lowers tuning OMR-NED by more than 0.005 (mean over the 3 round C starts).

## Pieces
- Checkpoints: round C beat2.agerender.s0, beat3.agerender.s1, beat3.agerender.s2 (ceil_beam/ckpt), frozen, eval mode.
- Probe head (one per checkpoint): MLP(256-256-GELU-1) on the final decoder state at each pitch/rest label position, L1 on x
  (picture heights at height 256). Training data: x-target lines = the 3,952 Verovio lines of the round C selection + 5,800 Verovio
  lines from 5,800 other PDMX scores (no line in the selection, none in the leak exclusion), each in 2 augmented copies made by the
  training augmentation (degrade olimpic + SMT augment, targets mapped as in E1). 200 extra lines are held out for E1; 580 extra
  lines (by score) are the probe's validation set (reported: L1 in px at height 256). Adam lr 1e-3, 20 epochs, batch 4096 states.
- n-best: the stored, scored round C beam-8 n-best (tuning: shared/inputs/hack53_roundc_raw_out.tgz; SMB dev2: hack53_smb_out.tgz).
  Each hypothesis is teacher-forced through its own checkpoint (encoder on the line image, decode path's load_image) to get x^ for
  each pitch/rest token.
- Onsets from the hypothesis's own LMX (delinearizer rules: chord shares the previous onset, grace = no time, backup/forward
  move time without dots, time-modification scales, rest:measure = bar length of the time signature).
- Penalty C(h) in picture heights, over notes that are not grace, not measure rests, not print-object:no:
  S1 = sum over same (bar, onset) groups of |x^ - group median|; S2 = sum over pairs with (bar, onset) strictly earlier of
  relu(x^_earlier - x^_later); C = S1 + S2.
- Rerank: #53 samebars rule (frozen, shared/scripts/sel_common.py): among hypotheses with the top-1's bar count, maximise
  (bar validity, logp - w * C). w = 0 reproduces #53 exactly (checked against the stored 0.1803 mean before anything else).
- w chosen on SMB dev2 only: grid {0, 0.25, 0.5, 1, 2, 4, 8, 16}, the w with the lowest mean SMB OMR-NED over the 3 starts.
  Tuning is then scored once at that w. (The SMB number is "chosen on SMB"; the full w curve on tuning is reported as
  "chosen on tuning, descriptive only".)

## Metric, margin, decision
Tuning OMR-NED (pinned scorer; the stored per-hypothesis ed/ng/np of the n-best, scored with efficient-musicdiff 646bef94),
paired with #53 samebars on the same n-best, 3 starts. Gain counts if the mean gain > 0.005, all 3 starts agree in sign, the song
bootstrap (2,000 resamples) CI of the pooled difference excludes zero, and non-tuplet lines are not worse (their CI not wholly > 0).
Also reported: rhythm specifically (the "right pitch, wrong time" cause cost and the wrong-length-bar share of the picked
hypotheses), tuplet / non-tuplet split, lines changed (better / worse).

## Really tested
Probe validation L1 below 16 px (one encoder column) on augmented held-out renders; on tuning the penalty separates hypotheses
(C differs within the samebars set for at least 20% of lines). If the probe cannot locate notes (val L1 >= 32 px), Invalid.

## Cost
CPU only on pippi (~48 processes): ~58k forward passes for probe data, ~7k encoder + 55k teacher-forced decodes for n-best.
About 1-2 h wall.

## Kill
w = 0 does not reproduce the stored #53 numbers: stop and debug the pipeline.

## This does not test
Heads trained jointly with the model (E1/E3), wider beams, other rerank rules, MuSViT.
