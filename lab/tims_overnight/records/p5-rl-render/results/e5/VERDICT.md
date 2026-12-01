Valid. Under recipe 'e5_rlArep_lr3' (PREREG 20261201T0730Z-e5-lr-dose), at budget '1,500 steps x 16 lines x 8 samples from round C s0, 2 seeds', e5_rlArep_lr3 scored greedy tuning OMR-NED 0.1842 (n=2; per seed 0.1806, 0.1878) vs the start checkpoint 0.1967: difference -0.0125 [-0.0244, +0.0004]; vs the matched control e5_sftrep_lr3 -0.0039 [-0.0149, +0.0075]. Margin 0.005. Hypothesis (gain > margin vs control and vs start, seeds agreeing, CI excluding zero): NOT supported (vs control: no; vs start: no).

All cells (mean over seeds; difference vs start and vs control, song-bootstrap 95% CI; '+reset' = P7 voice-block reset applied to system output):

| set | arm | decode | mean | vs start | vs control | non-tuplet vs start | tuplet lines vs start |
|---|---|---|---|---|---|---|---|
| tuning | e5_rlArep_lr3 | greedy | 0.1842 | -0.0125 [-0.0244, +0.0004] | -0.0039 [-0.0149, +0.0075] | -0.0261 [-0.0364, -0.0169] | +0.0221 |
| tuning | e5_rlArep_lr3 | s53 | 0.1674 | -0.0070 [-0.0212, +0.0102] | +0.0055 [-0.0068, +0.0178] | -0.0242 [-0.0352, -0.0153] | +0.0361 |
| tuning | e5_rlArep_lr3 | greedy+reset | 0.1735 | -0.0064 [-0.0171, +0.0039] | +0.0002 [-0.0104, +0.0114] | -0.0192 [-0.0283, -0.0117] | +0.0260 |
| tuning | e5_rlArep_lr3 | s53+reset | 0.1604 | -0.0006 [-0.0143, +0.0159] | +0.0073 [-0.0038, +0.0201] | -0.0185 [-0.0269, -0.0106] | +0.0444 |
| tuning | e5_sftrep_lr3 | greedy | 0.1881 | -0.0086 [-0.0218, +0.0040] | - | -0.0140 [-0.0284, +0.0003] | +0.0052 |
| tuning | e5_sftrep_lr3 | s53 | 0.1619 | -0.0125 [-0.0273, +0.0031] | - | -0.0200 [-0.0327, -0.0097] | +0.0060 |
| tuning | e5_sftrep_lr3 | greedy+reset | 0.1734 | -0.0066 [-0.0197, +0.0052] | - | -0.0112 [-0.0242, +0.0021] | +0.0052 |
| tuning | e5_sftrep_lr3 | s53+reset | 0.1531 | -0.0079 [-0.0236, +0.0077] | - | -0.0156 [-0.0289, -0.0028] | +0.0113 |
| smb | e5_rlArep_lr3 | greedy | 0.1434 | -0.0207 [-0.0308, -0.0118] | -0.0085 [-0.0163, +0.0002] | -0.0257 [-0.0356, -0.0168] | -0.0014 |
| smb | e5_rlArep_lr3 | s53 | 0.1326 | -0.0190 [-0.0298, -0.0098] | -0.0030 [-0.0108, +0.0052] | -0.0228 [-0.0342, -0.0128] | -0.0043 |
| smb | e5_rlArep_lr3 | greedy+reset | 0.1373 | -0.0142 [-0.0232, -0.0052] | -0.0041 [-0.0110, +0.0031] | -0.0179 [-0.0265, -0.0106] | +0.0002 |
| smb | e5_rlArep_lr3 | s53+reset | 0.1277 | -0.0144 [-0.0239, -0.0050] | +0.0006 [-0.0062, +0.0074] | -0.0177 [-0.0269, -0.0101] | -0.0014 |
| smb | e5_sftrep_lr3 | greedy | 0.1519 | -0.0122 [-0.0253, +0.0003] | - | -0.0219 [-0.0345, -0.0113] | +0.0254 |
| smb | e5_sftrep_lr3 | s53 | 0.1356 | -0.0160 [-0.0261, -0.0080] | - | -0.0241 [-0.0345, -0.0158] | +0.0151 |
| smb | e5_sftrep_lr3 | greedy+reset | 0.1414 | -0.0100 [-0.0226, +0.0030] | - | -0.0186 [-0.0287, -0.0094] | +0.0231 |
| smb | e5_sftrep_lr3 | s53+reset | 0.1272 | -0.0149 [-0.0255, -0.0055] | - | -0.0220 [-0.0318, -0.0148] | +0.0124 |

Checks: start checkpoint decoded on the same platform (H100) as the arms (1,394/1,396 tuning greedy lines identical to the stored decode); per-line baseline scores reproduced exactly on pippi; seeds agree in sign where marked in results.md; lines without tuplets improve in every cell (rule D-2026-11-24 holds); outputs inspected (results/hacking/, FINDINGS 06:35Z): no mass deletion, a minority of dense-triplet lines lose all tuplets in every fine-tuned arm including the SFT control.

Cost: about 3-4 H100-hours per RL run on MUSICA Linz (packed 2-3 per card), eval decodes about 0.5 H100-hour per model, scoring on pippi CPUs.

This does not show: results for other starts (s1, s2); behaviour beyond 1,500 steps or at other learning rates / KL weights; whether replay of the original data removes the tuplet collapse (E3); anything on the confirm tier.
