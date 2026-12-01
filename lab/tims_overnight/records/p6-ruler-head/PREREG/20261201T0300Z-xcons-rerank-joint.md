# P6 E3: x-consistency rerank with jointly trained ruler heads (E1 models)

Written 2026-12-01 ~02:57Z (real UTC; see the ledger), before any E3 compute (E1 training has not started).

## Hypotheses (falsifiable)
- H3a: on the beam-8 n-best of the E1 **ruler** models (40k, starts 0 and 1), adding the x-consistency penalty of their own ruler head to
  the #53 samebars rerank lowers tuning OMR-NED by more than 0.005 versus #53 alone on the same n-best.
- H3b (secondary): the same rerank gains less on the **ctrl** models (stop-gradient head), i.e. head accuracy is what makes x useful.
- System view (reported, not a decision): ruler + #53 + x vs ctrl + #53 (aux loss and decode-time use together).

## Method (identical to E2 except the x source)
- n-best: beam 8 (shared/scripts/decode_nbest.beam_nbest, all 8 finals) on tuning (1,396) and SMB dev2 (909), each E1 run.
- x^: the run's own head (stored in last.pt), teacher-forced on each hypothesis (scripts/tf_xpred.py, head 'ckpt').
- Scoring: scripts/score_hyps.py (pinned scorer, MAN env), every hypothesis.
- Penalty C = S1 + S2 (scripts/lmx_onsets.penalty), selection (bar validity, logp - w*C) within samebars; w = 0 is #53.
- w chosen on SMB per arm (grid {0, 0.25, 0.5, 1, 2, 4, 8, 16}, lowest mean SMB OMR-NED over the 2 starts); tuning scored once at that w.
- Decision (H3a): mean gain over the 2 ruler starts > 0.005, both same sign, song-bootstrap CI (pooled over starts) excludes zero,
  non-tuplet lines not worse. H3b reported as the difference of gains with its interval.
- Also reported: rhythm (wrong-length bar share of picks; R1 cause cost on picks if computed), lines changed, x^ diagnostics on scans
  (share of decreasing x^ between consecutive later-onset notes, chord-mate |dx|).

## Really tested
E1 ruler held-out x error < 16 px; on SMB scans the share of decreasing x^ pairs is clearly below the frozen-probe value (25%).
If the ruler head is no better than the probe on scans, E3 is Under-powered for the question "does an accurate x help".

## Cost
Decodes on hydra (in the E1 decode jobs); scoring ~74k hypotheses on pippi CPU (~1 h with 96 workers).

## Kill
w = 0 must equal #53 samebars computed by shared/scripts/sel_common.py on the same files.
