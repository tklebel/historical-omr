# PREREG addendum 2026-12-01T05:00Z — ts40k / ts40k-seeds23: also report every arm with P7's voice-block reset
(written before any ts40k or ts40k-seeds23 model output exists; the runs are still training)

## Why
Lead instruction (Tim approved, 2026-12-01 ~04:55Z): P7 E9 found that LMX models mis-size `<backup>` and that a parameter-free
voice-block reset of the predicted MusicXML lowers round C greedy NED by 0.0216 (n=3). Every LMX-model result must be reported
without and with the reset. This is also the strongest post-hoc fix of exactly the error TS is meant to prevent, so it is the
right second baseline for TS.

## What is added (nothing in the original preregs changes)
- Reset = P7's code, read-only (`scripts/reset_xml.py` imports P7 xbar.py md5 faed69cf..., rcmodel.py md5 e420b9e5...; the XML
  calls of rcsolver.py's "cursor" mode, use_beam false = P7 E9). Validated before use: on round C s0 greedy tuning it reproduces
  P7's E9 output files byte-for-byte (1,396/1,396) and its score exactly (0.17997, 0 lines differ). Applied only to predicted
  MusicXML (after the usual LMX -> MusicXML conversion; for TS after TS -> LMX -> MusicXML), never to truth. Scored by
  `scripts/score_xml.py` (the score_hyps.py calls on given files).
- Arms per seed: lmx, ts (primary, unchanged), lmxR, tsR (with reset).
- Reported comparisons, same statistics as the primary (song bootstrap 2,000, margin 0.005, sign agreement, CI, D-2026-11-24
  no-tuplet check), tuning and SMB dev2:
  1. ts vs lmx — the preregistered primary; its decision rule is unchanged.
  2. tsR vs lmxR — both arms with the reset (lead's rule).
  3. ts vs lmxR and tsR vs lmxR — is TS better than LMX with the post-hoc fix? Reported as secondary; the TS line of work is called
     "promising" for step 4 only if TS (with or without reset, whichever is the format's own decode path, stated) beats lmxR by the
     same rule (mean D < -0.005, all starts agree, CI excludes 0). Otherwise the verdict says TS does not add to LMX + reset.
- Also reported: share of lines and bars the reset changes per arm (TS output should rarely be shifted: its converter writes exact
  backups and explicit forwards; a voice that overlaps itself becomes a new block that the reset would move to the bar start).

## Cost
CPU only, minutes.
