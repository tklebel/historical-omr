# E4 verdict (prereg PREREG/20261201T0325Z-e4-musvit-replication.md; ledgered 03:20:20Z)

**Valid (tuning and SMB dev2).** Under recipe "MuSViT 40k fine-tuned (s0, s1) beam 8 + #53 samebars rerank + E2 with its
frozen settings (voice-block reset + per-bar solver using homr e12+E1 durations and x)", at budget "CPU only, minutes",
nothing chosen on these outputs:
- OLiMPiC tuning (1,396 lines): **0.18213 / 0.14401** (n=2) vs matched baseline **0.19678 / 0.15610**: mean difference
  **-0.01337**, 95% CI of the mean **[-0.01783, -0.00943]**, both starts negative; lines without tuplets -0.00715
  [-0.00953, -0.00500].
- SMB dev2 (909): **0.11660 / 0.10248** vs **0.12620 / 0.11257**: mean **-0.00984** [-0.01479, -0.00565], both negative;
  no-tuplet lines -0.00653 [-0.01143, -0.00292].
Checks: picks rescored exactly (0 mismatching lines on all four sets); same frozen code as E2.
Per-bar precision 0.72-0.84 (E2), 0.97-0.995 (reset alone). Decomposition: reset alone gives -0.0105 (tuning) and -0.0059
(SMB) of the totals.

This does not show: confirm/sealed tiers (untouched); n=3 (only two MuSViT starts exist). MuSViT s1 + rerank + E2 = 0.1440
on tuning (single system); how it combines with medoid/consensus is for the combination projects.
