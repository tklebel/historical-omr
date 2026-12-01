# E9 verdict (prereg PREREG/20261201T0342Z-e9-reset-greedy.md; ledgered 03:37:18Z)

**Valid (all four system x set cells).** Under recipe "greedy (beam 1) LMX decode, then every voice block of every bar reset
to the bar start (no parameters, nothing chosen on these outputs)", at budget "CPU, seconds per set":
- round C tuning (n=3): 0.19667 / 0.19971 / 0.21630 -> 0.17997 / 0.17704 / 0.19100, mean **-0.02156** [-0.02750, -0.01607];
  no-tuplet lines -0.01651 [-0.02218, -0.01167].
- round C SMB dev2 (n=3): mean **-0.01449** [-0.01959, -0.00990]; no-tuplet -0.01336.
- MuSViT 40k tuning (n=2): mean **-0.01301** [-0.01559, -0.01056]; no-tuplet -0.00813.
- MuSViT 40k SMB (n=2): mean **-0.00858** [-0.01359, -0.00463]; no-tuplet -0.00722.
All starts negative in every cell; margin 0.005. Baselines rescored exactly (0 mismatching lines vs stored greedy scores).
Per-bar precision of the reset 0.94-1.00.
For scale: round C greedy + reset (0.1827, n=3) is about as good as round C beam 8 + #53 rerank without reset (0.1803),
at beam-1 cost; with the rerank and E2 on top it reaches 0.1610.
This does not show: how the reset interacts with other projects' pipelines (consensus, medoid, hero) — they should apply it
in their own LMX->MusicXML step and re-measure.
