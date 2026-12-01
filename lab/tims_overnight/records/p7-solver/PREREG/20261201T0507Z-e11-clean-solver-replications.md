# P7 E11: frozen clean solver on MuSViT 40k (tuning) and on SMB dev2 (round C, MuSViT)

Written 2026-12-01 05:07Z (ledger UTC authoritative), before any E11 output exists. Depends on E10's frozen choice
(chosen on round C half A); nothing is chosen on MuSViT or SMB outputs.

## Hypothesis
The E10 frozen clean solver lowers OMR-NED by more than 0.005 (CI excluding zero, all starts negative, no-tuplet lines
not worse) on: (a) MuSViT 40k + #53 rerank on tuning half B (n=2: s0, s1; s1 also reported alone, as the lead asked);
(b) SMB dev2 round C + #53 (n=3) and MuSViT 40k + #53 (n=2), all 909 systems.

## Inputs (all clean)
- x and durations: homr e12 with the clean nets. Tuning: stored decodes. SMB: my CPU re-decode with the same package
  (decode_pkg/epoch_12cleannets_18b5ef9f, scripts/homr_dump.py; the re-decode is checked byte-identical to the stored clean
  decode on tuning before use).
- If E10 picks hero1 evidence: hero1 mix50 s0 step96000 greedy (tuning MusicXML as stored; SMB: its LMX-plus jsonl, 864 of
  909 systems, converted with the repo's train/lmxplus_target.lmxplus_to_musicxml, exported with git archive).
- If E10 picks "other LMX family" evidence: for MuSViT that is the round C #53 picks (s0-s2); for round C, MuSViT s0/s1.

## Matched baselines
#53 samebars picks of each start, rescored exactly (results/mv_baseline, results/smb_baseline). Secondary: reset alone.

## Cost
CPU only, minutes per run.
