# PREREG: bar-local constrained re-decoding of target bars (P2 idea 1)

**Hypothesis.** Replacing each "target bar" of the #53 pick (bar of wrong length where none of the 8 beam hypotheses with the pick's bar count is
valid) by the best valid bar from a bar-local constrained beam (W=64, keep K=16 valid bars), accepted only when the full-line model
log-prob drops by at most T nats, lowers pooled OMR-NED on OLiMPiC scanned tuning by more than 0.005 vs the #53 samebars rerank (n=3).

**Method.** scripts/bar_redecode.py. Prefix = pick tokens through the 'measure' that opens the bar; local beam over the bar with lmxtrack
(= bartrack, agrees on 43,263/43,263 s0 beam bars); partial bars whose settled staff length exceeds e are pruned; a bar finishes at 'measure'
or '<eos>' and is kept only if valid (all staves == e, or first bar with agreeing staves < e). e = time signature in force, else E (#53
expected). The K best valid bars are spliced into the pick (other bars unchanged) and rescored by teacher forcing (full-line log-prob).
Each target bar is handled independently against the original pick. Selection per bar: best candidate by full-line log-prob; accept if
Δ = full_lp(new) − full_lp(pick) ≥ −T. Accepted bars of a line are spliced together.

**T is chosen on SMB dev2** (grid 0, 0.5, 1, 2, 3, 5, 8, 12, 20, ∞; the T with the lowest mean SMB NED over s0/s1/s2; ties to the smaller T),
then applied unchanged to tuning. Tuning numbers at other T are reported as a curve and labelled "chosen on tuning" if used.

**Metric and margin.** Pooled OMR-NED, pinned scorer (efficient-musicdiff 646bef94, scorer venv, project LMX converter), margin 0.005.
**Matched baseline.** #53 samebars pick of the same beam-8 n-best (same checkpoints round C s0/s1/s2, same scorer); reproduced exactly:
tuning 0.1743 / 0.1748 / 0.1919, SMB 0.1516 / 0.1575 / 0.1631. Only the target bars differ.
**Starts.** round C s0, s1, s2 (n=3). Song bootstrap 2,000 resamples (seed 0), mean over starts, sign agreement. Success: mean gain > 0.005,
all three starts lower, 95% CI of the mean gain excludes zero, and lines without tuplets (truth has `<time-modification`) not worse
(their mean change CI upper bound must not be > 0 with mean > 0.002).

**Also reported (descriptive).** Per method: target bars with ≥1 valid candidate (invalid→valid rate), accepted share, and whether the
bar is right: for lines whose bar count equals the truth's, per bar (music21) the multiset of (staff, onset, duration) [rhythm right] and
(staff, onset, duration, pitch or rest) [right] vs the truth bar, for original bar, accepted bar and the best-of-K (oracle). Split by
first / middle / last bar of the line.

**Really tested** = all target bars of all 6 runs decoded (a bar may yield zero valid candidates: counted), lines scored with zero
conversion failures beyond the baseline's, baseline reproduced in the same scoring code.
**Cost.** ~5 GPU-min per run (freja, one card), scoring ~10 CPU-min per T per run.
**Kill.** If fewer than 30% of target bars get any valid candidate, or SMB shows no T with mean gain ≥ 0.002, report Under-powered/negative
and move to idea 2/3 (tuning still scored at T chosen on SMB for the record).
**Variants (secondary, not the claim).** Bar-local Δ instead of full-line Δ; "continue decoding" variant (re-decode the suffix after the
constrained bar) only if the splice variant shows a signal.
