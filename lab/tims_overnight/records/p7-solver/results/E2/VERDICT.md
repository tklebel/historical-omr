# E2 verdict (prereg PREREG/20261201T0340Z-e2-bar-solver-roundc.md; ledgered 02:57:44Z — the filename's time label is wrong)

**Valid.** Under recipe "round C (beat2.agerender.s0, beat3.agerender.s1, beat3.agerender.s2) beam 8 + #53 samebars rerank,
then P7 E2: voice blocks reset to the bar start (round C's predicted <backup> sizes are often wrong) and every bar that still
fails the voice-sum check re-timed by an exact per-voice search over durations (homr e12+E1's duration of the same note,
other beam hypotheses' durations, triplet/dot/halve/double alternatives) with soft x constraints from homr's note positions",
at budget "CPU only, ~1 min per start", it scored **0.16505 / 0.15226 / 0.17786 on held-out half B (627 lines; n=3 starts)**
vs matched baseline round C + #53 rerank **0.17901 / 0.17108 / 0.20212** (n=3): mean difference **-0.01901**, song-bootstrap
95% interval of the 3-start mean **[-0.02567, -0.01234]**, margin 0.005, all three starts negative (-0.01396, -0.01882,
-0.02425). On all 1,396 tuning lines: mean 0.18032 -> 0.16099 (-0.01933, [-0.02429, -0.01490]).

Checks: picks rescored exactly (0 mismatching lines per start); the in-place writer round-trips the unmodified picks exactly;
lines without tuplets improve (B mean -0.01692, [-0.02397, -0.00995]); settings frozen on half A before B (FROZEN.sha256);
per-bar precision on B 0.73 / 0.78 / 0.80 (s0/s1/s2).
Decomposition (same runs): resetting voice blocks alone gives B mean -0.01552 ([-0.02338, -0.00895]), per-bar precision
0.85-0.93; the homr-informed duration solver adds about -0.0035 on B (A: -0.0052). Without homr's durations the solver did
worse than the reset alone on A (sweep rc1: -0.0120 vs -0.0144), so the cross-system evidence is what makes it work.

Cost: CPU only (homr e12 decode reused from E1; ~1 min per start for solver + scoring on 32 cores).

This does not show: confirm/sealed tiers (untouched); SMB dev2 (E3); whether the reset belongs inside the #53 rerank (bar
validity of all beam hypotheses after the reset) — not tested; that the gains stack with consensus/medoid combinations
(other projects). The voice-block reset was found on tuning while building E2 (chosen on tuning); it is a fixed rule with
no parameters.
