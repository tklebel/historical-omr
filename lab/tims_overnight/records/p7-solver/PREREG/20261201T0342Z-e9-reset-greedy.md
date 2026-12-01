# P7 E9: voice-block reset on greedy LMX outputs (round C, MuSViT)

Written 2026-12-01 ~03:42Z (ledger UTC authoritative), before any E9 output exists.

## Hypothesis
The parameter-free voice-block reset (every voice block of every bar starts at the bar start; `rcsolver.py` mode "cursor",
unchanged code) lowers OMR-NED of greedy (beam 1) outputs by more than 0.005 for round C (3 starts) and MuSViT 40k (2 starts),
on OLiMPiC tuning and on SMB dev2 (mean over starts, all starts negative, CI excluding zero), no-tuplet lines not worse.

## Design
Inputs: shared/inputs greedy MusicXML (round C xml_greedy/<pid>/0.musicxml; MuSViT out/xml/greedy.<s>.<set>/<pid>/0.musicxml).
Baselines: those files rescored with the pinned scorer (must match the stored greedy_scored per-line edits).
No parameters; nothing chosen on these outputs. Each set run once.

## Cost
CPU only, minutes.
