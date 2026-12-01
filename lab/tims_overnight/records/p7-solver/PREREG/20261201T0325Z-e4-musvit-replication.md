# P7 E4: frozen E2 on MuSViT 40k + #53 rerank outputs (tuning and SMB dev2)

Written 2026-12-01 ~03:25Z (ledger UTC authoritative), before any solver output on MuSViT exists. Done before: MuSViT 40k
fine-tuned n-best (shared/inputs/hack53_musvit_out.tgz) extracted; #53 samebars selections recomputed from the stored
per-hypothesis scores: tuning s0 0.19678, s1 0.15610; SMB s0 0.12620, s1 0.11257 (as in the #53 MuSViT table).

## Hypothesis
E2 with its frozen settings (params/E2_frozen.json; voice-block reset + per-bar solver with homr e12+E1 durations and x),
applied unchanged to MuSViT 40k + #53 samebars outputs, lowers OMR-NED by more than 0.005 (mean of the 2 starts, both
negative, song-bootstrap CI of the mean excluding zero) on OLiMPiC tuning (1,396 lines) and on SMB dev2 (909), and lines
without tuplets are not worse.

## Design
No setting is chosen on MuSViT outputs. Same frozen code (results/E2/FROZEN.sha256; environment variables point to MuSViT
dirs; the beam XML tree is exposed through symlinks in the layout the solver expects). Starts: musvit40k.ft.s0 and .s1.
homr side: tuning runs/ALL_E1, SMB runs/SMB_E1. Reset-only decomposition reported.
Baselines: the samebars picks, materialised and rescored with the pinned scorer (must reproduce the stored per-line edits).

## Decision rule
Per set (tuning, SMB): mean gain > 0.005, both starts negative, CI of the mean excludes zero, no-tuplet lines not worse.

## Cost / kill
CPU only, minutes. Each set run once.
