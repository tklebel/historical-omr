# Issue #53: bar-sum rescoring of the beam

Plan (fixed before the new arms ran): issue #53, comment of 2026-11-30. Verdict: issue #53.

Rule: `s0_first_run/select.py`, variant "samebars": among the beam-8 hypotheses with the same bar count as the top-1, pick the one with the largest share of bars whose every staff length equals the expected bar length (time signature in force, else the most common staff length of the line's non-first bars); ties by log-probability. No ground truth is used.

Generated tables (do not edit by hand; each is written by the script beside it from the scored hypothesis files):
- `roundc/results.md`: round C starts s0, s1, s2 on OLiMPiC scanned tuning (1,396 lines); split by lines with and without tuplets; per-line consensus across starts.
- `smb/results.md`: the same three starts on SMB dev2 (909 systems).
- `musvit/results.md`: musvit40k.ft s0, s1 on tuning and SMB dev2.
- `s0_first_run/`: the scripts of the first s0 run (n-best decoder, scorer, selection, bootstrap).

All numbers are manifest scoring (pinned efficient-musicdiff 646bef94, project converters), no ledger rows. Raw decodes and scored hypotheses (about 60 MB) are kept off git; ask Tim. Decoding ran on pippi with torch 2.11.0+cu128 (Blackwell); the greedy re-decodes reproduce the stored predictions and scores, which is the check that this does not change outputs.
