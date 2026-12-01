# P7 E7: voice-position alternatives in the homr solver (E1 + position head)

Written 2026-12-01 ~03:34Z (ledger UTC authoritative), before any E7 output exists. Observation before this prereg (no
solver output involved): in E1's flagged bars on half A that E1 could not solve (217), 178 contain a note whose
voice-position head (upper/upper2/lower/lower2) gives another position p >= 0.05; same in 177 of 309 solved bars.

## Hypothesis
Letting the E1 solver also move a note (or a same-position chord chunk) to another voice position, priced by the decoder's
position-head probabilities (w_model * (log p_cur - log p_alt) + c_pos), lowers OMR-NED of homr e12 + E1 on held-out half B
by more than 0.005 (CI excluding zero), lines without tuplets not worse, and replicates on SMB dev2 with frozen settings.

## Design
- Position variants per flagged bar: single chunk moves with p_alt >= pmin_pos among upper<->upper2, lower<->lower2,
  upper<->lower (staff change) — the cheapest M; composed with E1's grouping variants (each grouping variant x {no position
  change, each position move}). Same exact duration search; same cap; abstain otherwise. Written through homr's generator.
- Parameters chosen on half A: c_pos in {0.5, 1, 2}, pmin_pos in {0.01, 0.05}, staff changes allowed or not (all else
  frozen at E1). B run once with the frozen choice; then SMB dev2 once.
- Matched baseline: E1 frozen outputs (same lines).

## Decision rule
On B: gain vs E1 > 0.005, CI excludes zero, no-tuplet lines not worse. (If the best A gain vs E1 < 0.002, stop: B not run.)

## Cost
CPU only; minutes per run.
