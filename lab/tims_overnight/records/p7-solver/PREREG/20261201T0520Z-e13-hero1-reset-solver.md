# P7 E13: voice-block reset and clean solver on hero1 (greedy, mix50 s0 step96000)

Written 2026-12-01 ~05:20Z (ledger UTC authoritative), before any E13 output exists (I have not parsed, rewritten or
rescored hero1 outputs yet; only converted SMB LMX-plus to MusicXML and checked the converter on 60 stored tuning files).

## Why
hero1 is the strongest clean single system with predictions on pippi (greedy 0.15657 tuning, 0.11732 SMB). It is an LMX(-plus)
decoder like round C and MuSViT, whose mis-sized <backup> predictions the reset fixes (E9: greedy -0.013 to -0.022).

## Hypotheses (n=1: one decode exists on pippi)
- H1 (primary): the parameter-free voice-block reset (rcsolver.py mode "cursor", code unchanged) lowers OMR-NED of hero1
  greedy by more than 0.005 on OLiMPiC tuning (all 1,396 lines; nothing is chosen, so all lines count; half B reported too)
  and on SMB dev2 (the 864 systems whose hero1 predictions are on pippi; the other 45 are excluded from both arms), CI
  excluding zero, lines without tuplets not worse.
- H2 (secondary): the E10 solver structure with clean evidence, one pre-specified configuration (no tuning on hero1):
  E2_frozen parameters, x and durations from clean-nets homr, durations from round C #53 picks (s0-s2) and MuSViT 40k #53
  picks (s0, s1) at c_ev 0.5, no beam alternatives (hero1 beams are not on pippi). Claimed beyond the reset only if it beats
  reset alone by more than 0.005 with CI excluding zero on tuning and on SMB.

## Matched baseline
hero1 greedy MusicXML as stored (tuning) / converted with the repo converter at hero1's commit (SMB), rescored with the
pinned scorer; per-line edits must equal the stored result (eval/results/hero1.mix50.s0.step96000) on every scored line.

## Report
Per-bar repair precision before rescoring; share of lines the bar model cannot parse (left unchanged); song bootstrap 2,000.

## Cost
CPU only, minutes.
