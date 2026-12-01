# E1 verdict (prereg PREREG/20261201T0226Z-e1-bar-solver-homr.md)

**Valid.** Under recipe "homr e12 greedy decode (stored run, re-decoded byte-identically with per-token probabilities) +
P7 per-bar solver (flag invalid bars on homr's own timing; exact uniform-cost search over per-note durations and chord-token
grouping edits, costs from the decoder's probabilities + fixed structural costs; written by homr's own generator)", at budget
"CPU only, ~20 s per full run on 64 cores", the solver scored **0.16124 on held-out half B (627 lines, n=1)** vs matched baseline
homr e12 **0.17781** (n=1): difference **-0.01657**, song-bootstrap 95% interval **[-0.02833, -0.00738]**, margin 0.005.
On all 1,396 tuning lines: 0.17374 -> 0.15532 (-0.01842, [-0.02542, -0.01230]).

Checks: baseline rescored exactly (0.17373908, 0 mismatching lines); re-decode byte-identical (1395/1395); identity
regeneration through generate_xml reproduces every stored file; solver clock re-implementation equals homr's GroupClock on
33,801 groups; lines without tuplets not worse (B: -0.01307, [-0.02837, -0.00184]); tuplet lines B -0.02703; settings
frozen on half A before B was run (hashes in FROZEN.sha256); A/B outputs identical to the all-lines run (deterministic).
Per-bar repair precision (truth notes matched by onset, pitch, duration): B 0.659 (151 improved / 78 worse of 280 changed
bars; 53 became fully correct, 14 correct bars broken); all 0.652.

Cost: CPU only; full decode-with-probabilities 4 min on 192 cores (once); solver ~20 s + scoring ~10 s on 64 cores.

This does not show: anything about confirm/sealed tiers (not touched); n>1 (homr decoding is deterministic, there are no
starts); that the flag rule and solver design generalise beyond OLiMPiC scans (flag rule shaped on tuning: "chosen on
tuning"); gains on round C outputs (E2); SMB dev2 (not run: homr e12 SMB outputs not available here).
The single-parameter sweep on A was flat (all settings within ~0.0006 of the frozen one except clearly worse ones), so the
frozen setting is not a sharp optimum picked on noise.
