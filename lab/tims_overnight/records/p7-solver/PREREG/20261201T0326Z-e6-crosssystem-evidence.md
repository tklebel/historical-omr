# P7 E6: cross-system duration evidence in the per-bar solvers

Written 2026-12-01 ~03:26Z (ledger UTC authoritative), before any E6 output exists.

## Hypothesis
Adding, as candidate durations for the notes of a flagged bar, the durations that the other systems' reranked outputs give the
same notes (pitch-aligned per staff), at a cost that falls with the number of systems agreeing, lowers OMR-NED vs the
matched P7 outputs (E1 for homr, E2 for round C and MuSViT) by more than 0.005 on held-out tuning half B (mean over starts,
all starts negative, CI excluding zero), lines without tuplets not worse; and replicates on SMB dev2 with frozen settings.

## Design
- Systems (tuning and SMB): homr e12 (+E1), round C s0/s1/s2 #53 picks, MuSViT 40k s0/s1 #53 picks.
- Evidence for a system = the other systems' outputs (durations only; durations are unchanged by the voice-block reset, so
  the original picks are used; for homr as evidence, homr+E1). A round C start does not use itself; other round C starts
  and MuSViT starts count as separate systems.
- Alignment: per staff LCS on step+octave in (bar, onset, pitch) order (as E2's homr alignment).
- Candidate cost for duration d of an event: c_ev / n_d (n_d = number of evidence systems giving d); combined with the
  existing candidates by minimum. For homr (E1 solver), durations map to homr tokens (simplest spelling in its vocabulary).
- One new weight c_ev (and the existing E1/E2 settings fixed) chosen on half A (values 0.5, 1, 2, 4); B run once.
- Then SMB dev2 with the frozen c_ev (no SMB tuning).

## Matched baselines
E1 outputs (homr), E2 outputs (round C s0-s2, MuSViT s0-s1), same lines; only the extra candidates differ.

## Decision rule
Per system family on B: mean gain > 0.005, all starts negative, CI of the mean excludes zero, no-tuplet lines not worse.

## Cost / kill
CPU only. If on A no c_ev value gives a mean gain > 0.002 for a family, that family is not run on B.
