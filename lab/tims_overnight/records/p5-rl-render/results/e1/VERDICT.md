Valid. Under recipe 'e1_rlA' (PREREG 20261201T0310Z-e1-rl-barvalid), at budget '1,500 steps x 16 lines x 8 samples from round C s0, 2 seeds', e1_rlA scored greedy tuning OMR-NED 0.1909 (n=2; per seed 0.1897, 0.1921) vs the start checkpoint 0.1967: difference -0.0058 [-0.0157, +0.0045]; vs the matched control e1_sft -0.0011 [-0.0095, +0.0089]. Margin 0.005. Hypothesis (gain > margin vs control and vs start, seeds agreeing, CI excluding zero): NOT supported (vs control: no; vs start: no).

All cells (mean over seeds; difference vs start and vs control, song-bootstrap 95% CI; '+reset' = P7 voice-block reset applied to system output):

| set | arm | decode | mean | vs start | vs control | non-tuplet vs start | tuplet lines vs start |
|---|---|---|---|---|---|---|---|
| tuning | e1_rlA | greedy | 0.1909 | -0.0058 [-0.0157, +0.0045] | -0.0011 [-0.0095, +0.0089] | -0.0147 [-0.0217, -0.0083] | +0.0171 |
| tuning | e1_rlA | s53 | 0.1746 | +0.0003 [-0.0137, +0.0169] | +0.0093 [-0.0010, +0.0197] | -0.0142 [-0.0214, -0.0085] | +0.0366 |
| tuning | e1_rlA | greedy+reset | 0.1785 | -0.0014 [-0.0100, +0.0075] | -0.0005 [-0.0085, +0.0087] | -0.0096 [-0.0154, -0.0044] | +0.0196 |
| tuning | e1_rlA | s53+reset | 0.1649 | +0.0039 [-0.0093, +0.0188] | +0.0097 [+0.0004, +0.0199] | -0.0092 [-0.0146, -0.0039] | +0.0368 |
| tuning | e1_rlAB | greedy | 0.1862 | -0.0105 [-0.0180, -0.0027] | -0.0058 [-0.0160, +0.0048] | -0.0162 [-0.0231, -0.0097] | +0.0042 |
| tuning | e1_rlAB | s53 | 0.1678 | -0.0066 [-0.0164, +0.0026] | +0.0024 [-0.0084, +0.0140] | -0.0150 [-0.0213, -0.0092] | +0.0143 |
| tuning | e1_rlAB | greedy+reset | 0.1754 | -0.0046 [-0.0110, +0.0026] | -0.0037 [-0.0138, +0.0076] | -0.0104 [-0.0167, -0.0050] | +0.0102 |
| tuning | e1_rlAB | s53+reset | 0.1592 | -0.0018 [-0.0110, +0.0069] | +0.0040 [-0.0069, +0.0155] | -0.0098 [-0.0151, -0.0046] | +0.0182 |
| tuning | e1_sft | greedy | 0.1920 | -0.0046 [-0.0202, +0.0095] | - | -0.0149 [-0.0291, -0.0028] | +0.0216 |
| tuning | e1_sft | s53 | 0.1653 | -0.0090 [-0.0272, +0.0082] | - | -0.0193 [-0.0316, -0.0082] | +0.0166 |
| tuning | e1_sft | greedy+reset | 0.1791 | -0.0009 [-0.0145, +0.0124] | - | -0.0112 [-0.0240, -0.0001] | +0.0254 |
| tuning | e1_sft | s53+reset | 0.1552 | -0.0058 [-0.0233, +0.0120] | - | -0.0152 [-0.0283, -0.0031] | +0.0174 |
| smb | e1_rlA | greedy | 0.1468 | -0.0174 [-0.0266, -0.0094] | -0.0097 [-0.0193, -0.0000] | -0.0214 [-0.0311, -0.0123] | -0.0021 |
| smb | e1_rlA | s53 | 0.1349 | -0.0167 [-0.0238, -0.0104] | -0.0017 [-0.0093, +0.0056] | -0.0202 [-0.0293, -0.0117] | -0.0034 |
| smb | e1_rlA | greedy+reset | 0.1385 | -0.0130 [-0.0208, -0.0059] | -0.0075 [-0.0161, +0.0010] | -0.0162 [-0.0239, -0.0093] | -0.0005 |
| smb | e1_rlA | s53+reset | 0.1307 | -0.0114 [-0.0183, -0.0055] | +0.0016 [-0.0041, +0.0077] | -0.0147 [-0.0221, -0.0085] | +0.0012 |
| smb | e1_rlAB | greedy | 0.1397 | -0.0244 [-0.0340, -0.0158] | -0.0168 [-0.0266, -0.0066] | -0.0288 [-0.0396, -0.0184] | -0.0077 |
| smb | e1_rlAB | s53 | 0.1299 | -0.0218 [-0.0298, -0.0151] | -0.0068 [-0.0145, +0.0015] | -0.0263 [-0.0361, -0.0172] | -0.0045 |
| smb | e1_rlAB | greedy+reset | 0.1334 | -0.0181 [-0.0271, -0.0102] | -0.0127 [-0.0212, -0.0041] | -0.0216 [-0.0314, -0.0135] | -0.0047 |
| smb | e1_rlAB | s53+reset | 0.1245 | -0.0176 [-0.0254, -0.0106] | -0.0045 [-0.0112, +0.0026] | -0.0212 [-0.0294, -0.0136] | -0.0036 |
| smb | e1_sft | greedy | 0.1565 | -0.0076 [-0.0205, +0.0045] | - | -0.0183 [-0.0315, -0.0082] | +0.0336 |
| smb | e1_sft | s53 | 0.1366 | -0.0150 [-0.0245, -0.0062] | - | -0.0231 [-0.0323, -0.0137] | +0.0162 |
| smb | e1_sft | greedy+reset | 0.1461 | -0.0054 [-0.0169, +0.0054] | - | -0.0146 [-0.0250, -0.0068] | +0.0303 |
| smb | e1_sft | s53+reset | 0.1290 | -0.0131 [-0.0232, -0.0045] | - | -0.0202 [-0.0293, -0.0127] | +0.0144 |

Checks: start checkpoint decoded on the same platform (H100) as the arms (1,394/1,396 tuning greedy lines identical to the stored decode); per-line baseline scores reproduced exactly on pippi; seeds agree in sign where marked in results.md; lines without tuplets improve in every cell (rule D-2026-11-24 holds); outputs inspected (results/hacking/, FINDINGS 06:35Z): no mass deletion, a minority of dense-triplet lines lose all tuplets in every fine-tuned arm including the SFT control.

Cost: about 3-4 H100-hours per RL run on MUSICA Linz (packed 2-3 per card), eval decodes about 0.5 H100-hour per model, scoring on pippi CPUs.

This does not show: results for other starts (s1, s2); behaviour beyond 1,500 steps or at other learning rates / KL weights; whether replay of the original data removes the tuplet collapse (E3); anything on the confirm tier.
