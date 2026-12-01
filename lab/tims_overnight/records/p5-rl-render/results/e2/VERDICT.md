Valid. Under recipe 'e2_rlN' (PREREG 20261201T0314Z-e2-rl-truthreward), at budget '1,500 steps x 16 lines x 8 samples from round C s0, 2 seeds', e2_rlN scored greedy tuning OMR-NED 0.1946 (n=2; per seed 0.1964, 0.1927) vs the start checkpoint 0.1967: difference -0.0021 [-0.0168, +0.0126]; vs the matched control e1_sft +0.0025 [-0.0082, +0.0134]. Margin 0.005. Hypothesis (gain > margin vs control, seeds agreeing, CI excluding zero): NOT supported (vs control: no; vs start: no).

All cells (mean over seeds; difference vs start and vs control, song-bootstrap 95% CI; '+reset' = P7 voice-block reset applied to system output):

| set | arm | decode | mean | vs start | vs control | non-tuplet vs start | tuplet lines vs start |
|---|---|---|---|---|---|---|---|
| tuning | e2_rlN | greedy | 0.1946 | -0.0021 [-0.0168, +0.0126] | +0.0025 [-0.0082, +0.0134] | -0.0206 [-0.0292, -0.0127] | +0.0453 |
| tuning | e2_rlN | s53 | 0.1773 | +0.0030 [-0.0129, +0.0213] | +0.0120 [+0.0006, +0.0228] | -0.0177 [-0.0258, -0.0107] | +0.0550 |
| tuning | e2_rlN | greedy+reset | 0.1808 | +0.0009 [-0.0128, +0.0141] | +0.0017 [-0.0085, +0.0120] | -0.0170 [-0.0252, -0.0103] | +0.0466 |
| tuning | e2_rlN | s53+reset | 0.1656 | +0.0046 [-0.0103, +0.0211] | +0.0104 [-0.0002, +0.0220] | -0.0141 [-0.0206, -0.0084] | +0.0517 |
| tuning | e2_rlAN | greedy | 0.1861 | -0.0106 [-0.0197, -0.0014] | -0.0060 [-0.0145, +0.0033] | -0.0160 [-0.0233, -0.0090] | +0.0032 |
| tuning | e2_rlAN | s53 | 0.1697 | -0.0047 [-0.0170, +0.0087] | +0.0043 [-0.0054, +0.0151] | -0.0136 [-0.0197, -0.0083] | +0.0176 |
| tuning | e2_rlAN | greedy+reset | 0.1749 | -0.0050 [-0.0133, +0.0031] | -0.0041 [-0.0124, +0.0056] | -0.0102 [-0.0164, -0.0043] | +0.0080 |
| tuning | e2_rlAN | s53+reset | 0.1605 | -0.0005 [-0.0115, +0.0124] | +0.0053 [-0.0036, +0.0158] | -0.0090 [-0.0148, -0.0031] | +0.0210 |
| tuning | e1_sft | greedy | 0.1920 | -0.0046 [-0.0202, +0.0095] | - | -0.0149 [-0.0291, -0.0028] | +0.0216 |
| tuning | e1_sft | s53 | 0.1653 | -0.0090 [-0.0272, +0.0082] | - | -0.0193 [-0.0316, -0.0082] | +0.0166 |
| tuning | e1_sft | greedy+reset | 0.1791 | -0.0009 [-0.0145, +0.0124] | - | -0.0112 [-0.0240, -0.0001] | +0.0254 |
| tuning | e1_sft | s53+reset | 0.1552 | -0.0058 [-0.0233, +0.0120] | - | -0.0152 [-0.0283, -0.0031] | +0.0174 |
| smb | e2_rlN | greedy | 0.1496 | -0.0145 [-0.0274, -0.0020] | -0.0069 [-0.0146, +0.0006] | -0.0272 [-0.0364, -0.0185] | +0.0345 |
| smb | e2_rlN | s53 | 0.1364 | -0.0152 [-0.0273, -0.0030] | -0.0002 [-0.0082, +0.0069] | -0.0280 [-0.0377, -0.0200] | +0.0345 |
| smb | e2_rlN | greedy+reset | 0.1403 | -0.0112 [-0.0229, +0.0016] | -0.0058 [-0.0120, +0.0006] | -0.0223 [-0.0300, -0.0145] | +0.0322 |
| smb | e2_rlN | s53+reset | 0.1290 | -0.0131 [-0.0252, +0.0002] | +0.0000 [-0.0067, +0.0067] | -0.0244 [-0.0323, -0.0173] | +0.0309 |
| smb | e2_rlAN | greedy | 0.1456 | -0.0185 [-0.0268, -0.0111] | -0.0109 [-0.0209, -0.0009] | -0.0201 [-0.0292, -0.0121] | -0.0125 |
| smb | e2_rlAN | s53 | 0.1348 | -0.0168 [-0.0229, -0.0115] | -0.0018 [-0.0094, +0.0059] | -0.0193 [-0.0274, -0.0124] | -0.0072 |
| smb | e2_rlAN | greedy+reset | 0.1383 | -0.0132 [-0.0191, -0.0079] | -0.0078 [-0.0169, +0.0009] | -0.0139 [-0.0208, -0.0078] | -0.0108 |
| smb | e2_rlAN | s53+reset | 0.1302 | -0.0119 [-0.0170, -0.0069] | +0.0012 [-0.0045, +0.0073] | -0.0140 [-0.0191, -0.0097] | -0.0035 |
| smb | e1_sft | greedy | 0.1565 | -0.0076 [-0.0205, +0.0045] | - | -0.0183 [-0.0315, -0.0082] | +0.0336 |
| smb | e1_sft | s53 | 0.1366 | -0.0150 [-0.0245, -0.0062] | - | -0.0231 [-0.0323, -0.0137] | +0.0162 |
| smb | e1_sft | greedy+reset | 0.1461 | -0.0054 [-0.0169, +0.0054] | - | -0.0146 [-0.0250, -0.0068] | +0.0303 |
| smb | e1_sft | s53+reset | 0.1290 | -0.0131 [-0.0232, -0.0045] | - | -0.0202 [-0.0293, -0.0127] | +0.0144 |

Checks: start checkpoint decoded on the same platform (H100) as the arms (1,394/1,396 tuning greedy lines identical to the stored decode); per-line baseline scores reproduced exactly on pippi; seeds agree in sign where marked in results.md; lines without tuplets improve in every cell (rule D-2026-11-24 holds); outputs inspected (results/hacking/, FINDINGS 06:35Z): no mass deletion, a minority of dense-triplet lines lose all tuplets in every fine-tuned arm including the SFT control.

Cost: about 3-4 H100-hours per RL run on MUSICA Linz (packed 2-3 per card), eval decodes about 0.5 H100-hour per model, scoring on pippi CPUs.

This does not show: results for other starts (s1, s2); behaviour beyond 1,500 steps or at other learning rates / KL weights; whether replay of the original data removes the tuplet collapse (E3); anything on the confirm tier.
