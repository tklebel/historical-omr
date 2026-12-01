# Reward B (f12, frozen on tuning) on SMB dev2, round C s0 stored beam-8

| lines | within-line Spearman [95% CI] | across-line | rerank by B - top-1 [CI] | #53 + B tie-break - #53 [CI] | truth render beats top-1 |
|---|---|---|---|---|---|
| 909 | -0.307 [-0.348, -0.267] | -0.370 | -0.0084 [-0.0149, -0.0027] | -0.0013 [-0.0042, +0.0013] | 0.404 |

pooled NED of the stored hypotheses: top-1 0.1632, #53 0.1516; failures 53 {'render-staff': 29, 'scan': 24}

Probes: first bar only 0.999, notes to rests 0.998, pitches up a third 0.993

With P7's voice-block reset on every hypothesis: within-line -0.288 [-0.328, -0.249], across-line -0.365, rerank by B -0.0053 [-0.0104, -0.0004] vs top-1.
