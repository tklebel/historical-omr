# P7 E2: per-bar rhythm solver on round C + #53 rerank outputs, x from homr (tuning)

Written 2026-12-01T03:40Z, before any E2 solver output exists. Done before this prereg (no solver): round C samebars picks
re-materialised from shared/inputs (3 starts) and rescored exactly (0.17434 / 0.17477 / 0.19186, 0 mismatches); identity
rewrite of the picks through the new in-place MusicXML writer changes no score (s0, 1,396 lines); bar validity of s0 picks
cross-tabulated with truth classes (606 flagged bars, 63 truth-correct); 95% of s0 notes align to a homr note with x.
The flag rule mirrors E1's and was shaped on tuning: **chosen on tuning**.

## Hypothesis
Re-timing the bars of round C reranked outputs that fail the voice-sum check, by choosing per-event durations (homr's
duration for the same note, durations other beam hypotheses give the same note, triplet/dot/halve/double alternatives) under
the constraint that primary voices sum to the bar length and with x positions from homr's detections tying simultaneous
notes across voices, lowers OMR-NED of round C + #53 rerank on held-out half B by more than 0.005 (mean of 3 starts), all
three starts agreeing in sign, without making lines without tuplets worse.

## Design
- Inputs: round C beam-8 n-best (beat2.agerender.s0, beat3.agerender.s1, beat3.agerender.s2) and the frozen #53 samebars
  selection (shared/scripts/sel_common.py); homr e12 + E1 solver outputs (runs/ALL_E1, imgpos x per note).
- x: per staff LCS alignment of round C notes and homr notes on step+octave in (bar, onset, pitch) order; an event's x =
  median x of its matched notes; tolerance per line from the x spread inside homr's own chords (as E1).
- Flag (`rcmodel.bar_valid`): primary voice of each staff (lowest voice number) starts at 0 and all primary voices end
  together at E (time signature in force, else the line's most common self-consistent bar length); partial bars allowed
  at the first/last bar; secondary voices must not overflow.
- Solver per flagged bar: per voice, k-best duration assignments (exact best-first over events with onset state) with
  costs: keep 0; homr's duration of the matched note c_homr; a duration another beam hypothesis (same bar count) gives the
  same note c_beam; structural (x2/3, x3/2, dot toggle, x1/2, x2) c_struct; hard: primary voices sum to E (or agree at
  E' != E with cost c_len), secondary <= E; voices then combined by best-first over the product with soft x penalties
  (same x within tolerance but different onset: w_same; x order contradicting onset order: w_order). Abstain above a cost
  cap. Written in place (MusicXML durations, types, dots, time-modification, tuplet marks; divisions rescaled when needed).
- Settings chosen on half A (songs with even md5, as E1) using all three starts; B run once per start with frozen settings.

## Metrics
Per-bar repair precision (as E1) per start, reported before line rescoring. OMR-NED per start, pinned scorer; paired vs
the unchanged picks; mean over 3 starts; song bootstrap (2,000) of the 3-start mean difference; tuplet / no-tuplet split.

## Matched baseline
Round C + #53 samebars picks as stored (same checkpoints, same beam, same selection, same scorer); only the bar re-timing
differs. n=3 starts.

## Decision rule (on B)
Gain counts if mean gain > 0.005, all three starts negative, CI of the mean excludes zero, no-tuplet lines not worse.

## Really tested means
Solver ran on every flagged bar of B for all three starts with frozen settings; identity rewrite verified for all starts.

## Cost
CPU only; minutes per run.

## Kill criteria
Stop if per-bar precision on A stays below 0.55 or the best A setting gains < 0.002 (mean of 3 starts); B is then not run.

## Not tested here
Cross-attention x (#149); confidence from SMT token probabilities (not stored for the n-best); SMB dev2.
