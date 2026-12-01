# Reward B validation (round C s0 beam-8, OLiMPiC scanned tuning; variant chosen on the design half D, reported on held-out half H)

| half | lines | within-line Spearman [95% CI] | across-line Spearman | rerank by B minus top-1 [CI] | #53 with B tie-break minus #53 [CI] | truth render beats top-1 |
|---|---|---|---|---|---|---|
| D (design) | 667 | -0.306 [-0.359, -0.255] | -0.343 | -0.0030 [-0.0199, +0.0127] | +0.0011 [-0.0016, +0.0036] | 0.623 |
| H (held out) | 729 | -0.289 [-0.341, -0.238] | -0.442 | -0.0104 [-0.0184, -0.0011] | -0.0019 [-0.0064, +0.0024] | 0.702 |

Hacking probes on H (share of lines where the probe scores below the beam top-1):

- first bar only: 0.978 of 721
- notes to rests: 0.999 of 721
- pitches up a third: 0.975 of 721

Render/convert failures on H: 67 hypotheses {'render-staff': 3, 'render': 8, 'scan': 56}
Gate: {'within': True, 'rerank_not_worse': True, 'probes': True, 'pass': True}

With P7's voice-block reset applied to every hypothesis before scoring (held-out half H):

| half | within-line Spearman [95% CI] | across-line | rerank by B minus top-1 [CI] | #53 with B tie-break minus #53 [CI] |
|---|---|---|---|---|
| H + reset | -0.255 [-0.303, -0.210] | -0.421 | -0.0044 [-0.0119, +0.0034] | -0.0012 [-0.0057, +0.0029] |
