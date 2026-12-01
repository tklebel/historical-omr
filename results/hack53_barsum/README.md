# Issue #53: bar-sum rescoring of the beam

Plan (fixed before the new arms ran): issue #53, comment of 2026-11-30. Verdict: issue #53.

Round C start s0 is the exploratory run: it was decoded and scored against the truth on these tuning lines before the plan, and the rule's variant was settled after seeing it. Its files are reused unchanged as one of the three round C starts. The clean confirmations are s1, s2 (tuning), SMB dev2 (all three starts) and MuSViT 40k, each with an interval that excludes zero on its own.

Rule: `s0_first_run/select.py`, variant "samebars": among the beam-8 hypotheses with the same bar count as the top-1, pick the one with the largest share of bars whose every staff length equals the expected bar length (time signature in force; else the most common bar length among the line's non-first bars whose staves all agree, counted over all hypotheses of the line, ties broken by first occurrence, which in practice favours the higher log-probability hypothesis); ties by log-probability. No ground truth is used.

Generated tables (do not edit by hand; each is written by the script beside it from the scored hypothesis files):
- `roundc/results.md`: round C starts s0, s1, s2 on OLiMPiC scanned tuning (1,396 lines); split by lines with and without tuplets; per-line consensus across starts.
- `smb/results.md`: the same three starts on SMB dev2 (909 systems).
- `musvit/results.md`: musvit40k.ft s0, s1 on tuning and SMB dev2.
- `s0_first_run/`: the scripts of the first s0 run (n-best decoder, scorer, selection, bootstrap).

All numbers are manifest scoring (pinned efficient-musicdiff 646bef94, project converters), no ledger rows. Raw decodes and scored hypotheses (about 60 MB) are kept off git; ask Tim. Decoding ran on pippi with torch 2.11.0+cu128 (Blackwell); the greedy re-decodes reproduce the stored predictions and scores, which is the check that this does not change outputs.

## Relation to main (added at merge, 2026-12-01)

The scripts here are a record of what ran in Tim's folder; they do not rerun elsewhere. Main has the same idea as `ops/beam_rerank.py` (variant `barsum`) working on LMX tokens, with no conversion of the 8 hypotheses. Since 2026-12-01 it uses one rule shared with the RL reward, `train/barsum.py`. That rule is the rule of `s0_first_run/select.py` with three changes: a staff without a voice in the bar is not judged, a short last bar whose staves agree passes like the first bar, an empty bar is broken. Measurements, rule table and examples: `docs/reviews/barsum_unify_1201.md`.

Same checkpoints, OLiMPiC scanned tuning, OMR-NED (this folder against the main-tree rerank before the unification):

| model | here, rerank samebars | main `decode.beam8rerank.*` |
|---|---|---|
| round C s0 | 0.1743 | 0.1730 |
| musvit40k.ft.s1 | 0.1561 | 0.1470 |

The beam top-1 of the two decodes already differs for MuSViT (0.1730 here against 0.1695 on main), so part of the gap is the n-best decode, not the rule; the direction and size of the gain agree. On the pick (`hero1.mix50.s0/s1/s2.step96000`, OLiMPiC scanned tuning) main's rerank gives 0.1337 / 0.1186 / 0.1424 before the unification and 0.1337 / 0.1174 / 0.1416 with the shared rule. The three caveats of the first paragraph (not audited, s0 exploratory, no ledger rows) stay on every use of these numbers.
