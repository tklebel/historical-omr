# Stage 2: OMR-NED by format and training size (SMT from scratch, 40,000 steps x 16, OLiMPiC scanned tuning-dev, 1,396 lines; lower is better; not audited)

| format | 2,000 lines | 4,000 lines | 8,000 lines |
|---|---|---|---|
| kern | 0.5817 (n=3, sd 0.0120) | 0.4886 (n=3, sd 0.0097) | 0.4464 (n=3, sd 0.0075) |
| LMX | 0.5358 (n=3, sd 0.0130) | 0.4039 (n=3, sd 0.0095) | 0.3376 (n=5, sd 0.0123) |
| kern then LMX | 0.4664 (n=3, sd 0.0167) | 0.3962 (n=3, sd 0.0107) | 0.3720 (n=5, sd 0.0175) |
| kern+sep+LMX | 0.5205 (n=3, sd 0.0172) | 0.4295 (n=3, sd 0.0177) | 0.3989 (n=3, sd 0.0244) |

8,000-line column, all Linz or other H100 (D-2026-11-08-a): kern = 226-token rerun (the 219-token hel row was 0.4425 (n=3, sd 0.0152)); LMX = format2 H100 seeds 0-4; kern then LMX = Linz seeds 0-2 (407 tokens) plus H100 seeds 3-4 (400 tokens); kern+sep+LMX = Linz seeds 0-2 (407 tokens). The earlier hel rows were kern then LMX 0.3564 (n=3, sd 0.0035) and kern+sep+LMX 0.3766 (n=3, sd 0.0108): the Linz means are 0.018 and 0.022 higher than hel in the same direction; inside the larger sd, but an effect of about 0.02 cannot be ruled out at n=3. Kern-then-LMX seeds 3-4 used the 400-token vocabulary. 2,000 and 4,000: all Linz H100, vocabularies 226 (kern) and 407 (the two mixed formats). Lower is better; not audited.
