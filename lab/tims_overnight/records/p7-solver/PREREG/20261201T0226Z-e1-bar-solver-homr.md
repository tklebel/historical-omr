# P7 E1: per-bar rhythm solver on homr e12 (tuning)

Written 2026-12-01T02:26Z, before any solver output exists. Infrastructure done before this prereg (no solver involved):
homr e12 re-decoded on CPU with a capture of per-token softmax probabilities (output MusicXML byte-identical to the stored
run on all 1,395 lines; o0765 fails as stored); baseline rescored with the pinned scorer path: 0.17373908, 0 mismatching
lines; per-bar truth classes (ceil_bars rules) identical in counts to the ceilings table; a bar validity flag (homr's own
timing, `barlib.check_bar2`) was examined against truth classes (1,092 bars flagged, 974 of them wrong in truth).
The flag rule was shaped after seeing those tuning numbers: **chosen on tuning**.

## Hypothesis
Re-timing only the bars that homr's own timing marks invalid, by choosing per-note durations (model alternatives,
triplet/dot/halve alternatives) with an exact search that makes every primary voice carry on and end at the line's bar
length, lowers OMR-NED of homr e12 on the held-out half of tuning (songs B) by more than 0.005 vs the unchanged homr e12
output, without making lines without tuplets worse.

## Design
- Input: dumped generate_xml() input of homr e12 (same symbols that produced the stored MusicXML) + per-token rhythm
  probabilities + attention x (imgpos).
- Bars: homr's measure split and GroupClock timing (imported from the e12 package). Bar length per line: the most common
  self-consistent bar length (fallback: homr's median). Flag: `check_bar2` (primary voices start at 0, no gaps, end together
  at L; partial bars allowed at line start/end and next to repeat/double barlines; secondary voices must not overflow).
- Solver per flagged bar: exact best-first (uniform-cost) search over per-note durations, enumerating the k cheapest valid
  assignments; costs (a) model: w·(log p_cur − log p_alt) for top-k tokens, fixed learned costs for structural alternatives
  (×2/3 triplet, ×3/2 un-triplet, dot toggle, ×1/2, ×2) and chunk-uniform changes; hard (b) every primary voice sums to L
  with no gaps, tuplet groups complete (non-tuplet onsets on the binary grid); (c) x: groups at the same x (tolerance
  learned per line from the x spread inside homr's own chords) must share onsets — soft cost, and grouping (chord-token)
  changes as an optional second stage; (d) rerank the k-best with a rhythm prior (n-gram over voice-bar durations with
  metric phase) learned from OLiMPiC synthetic **train** labels (train ids only; no overlap with tuning songs).
  If no valid assignment exists under a cost cap, the bar is left unchanged (abstain).
- Output: edited symbols -> homr's own generate_xml() (identity regeneration must reproduce the stored MusicXML exactly).

## Split (fixed now)
Songs split by md5(song) parity: A (even, 51 songs, 769 lines) = development: all weights, caps and the prior weight are
chosen on A. B (odd, 49 songs, 627 lines) = held-out evaluation, run once with the settings frozen on A.
All 1,396 lines also reported. Everything is tuning-tier data; settings are "chosen on tuning (half A)".

## Metrics
1. Per-bar repair precision (reported before whole-line rescoring): among bars the solver changes, with music21 bar notes
   (onset, pitch, ql) vs truth: improved (more truth notes matched) / worse / same; fixed (class becomes correct);
   broken (was correct). Precision = improved / (improved + worse).
2. OMR-NED, pinned scorer (efficient-musicdiff 646bef94, scorer venv), pooled; paired vs homr e12 unchanged (same lines),
   song bootstrap 2,000 resamples, 95% CI; split by truth containing `<time-modification` (tuplet lines) or not.

## Matched baseline
homr e12 output as stored (0.1737 all; per half computed by the same script). Same checkpoints, same decoding (no
re-decoding differences: re-decoded output is byte-identical), same scorer; only the bar re-timing differs. n=1 (decoding
is deterministic; there are no starts).

## Decision rule
Gain counts if on B: mean gain > 0.005, CI excludes zero; lines without tuplets not worse (CI of their change not above 0).
Also report A and all (A is development, cannot count alone).

## Really tested means
Solver ran on every flagged bar of B with frozen settings; identity regeneration reproduces stored scores; per-bar precision
on B reported.

## Cost
CPU only. Solver: minutes on 64 cores. Rescoring: ~2 min per run on 64 cores. A dozen dev iterations.

## Kill criteria
- If per-bar repair precision on A stays below 0.6 after tuning, or the best A setting gains < 0.002 NED, stop E1 and
  report Invalid/negative; do not run B more than once.
- If identity regeneration does not reproduce the stored MusicXML, fix before any scoring.

## Not tested here
Round C outputs (no x for them yet; separate prereg), confidence from other heads, re-decoding with constraints.
