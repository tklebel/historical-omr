Valid. Under recipe 'e3_rlArep' (PREREG 20261201T0511Z-e3-rl-replay), at budget '1,500 steps x 16 lines x 8 samples from round C s0, 2 seeds', e3_rlArep scored greedy tuning OMR-NED 0.1817 (n=2; per seed 0.1791, 0.1844) vs the start checkpoint 0.1967: difference -0.0149 [-0.0251, -0.0049]; vs the matched control e3_sftrep -0.0059 [-0.0130, +0.0015]. Margin 0.005. Hypothesis (gain > margin vs control and vs start, seeds agreeing, CI excluding zero): NOT supported (vs control: no; vs start: yes).

All cells (mean over seeds; difference vs start and vs control, song-bootstrap 95% CI; '+reset' = P7 voice-block reset applied to system output):

| set | arm | decode | mean | vs start | vs control | non-tuplet vs start | tuplet lines vs start |
|---|---|---|---|---|---|---|---|
| tuning | e3_rlArep | greedy | 0.1817 | -0.0149 [-0.0251, -0.0049] | -0.0059 [-0.0130, +0.0015] | -0.0218 [-0.0304, -0.0141] | +0.0026 |
| tuning | e3_rlArep | s53 | 0.1666 | -0.0077 [-0.0207, +0.0081] | +0.0044 [-0.0023, +0.0113] | -0.0181 [-0.0265, -0.0114] | +0.0183 |
| tuning | e3_rlArep | greedy+reset | 0.1710 | -0.0090 [-0.0170, -0.0010] | -0.0041 [-0.0109, +0.0030] | -0.0146 [-0.0201, -0.0087] | +0.0056 |
| tuning | e3_rlArep | s53+reset | 0.1580 | -0.0030 [-0.0143, +0.0108] | +0.0047 [-0.0024, +0.0127] | -0.0122 [-0.0179, -0.0065] | +0.0199 |
| tuning | e3_sftrep | greedy | 0.1876 | -0.0090 [-0.0226, +0.0038] | - | -0.0202 [-0.0327, -0.0103] | +0.0196 |
| tuning | e3_sftrep | s53 | 0.1622 | -0.0122 [-0.0279, +0.0030] | - | -0.0228 [-0.0343, -0.0134] | +0.0144 |
| tuning | e3_sftrep | greedy+reset | 0.1751 | -0.0049 [-0.0188, +0.0074] | - | -0.0161 [-0.0268, -0.0069] | +0.0235 |
| tuning | e3_sftrep | s53+reset | 0.1532 | -0.0077 [-0.0237, +0.0074] | - | -0.0182 [-0.0303, -0.0076] | +0.0183 |
| smb | e3_rlArep | greedy | 0.1422 | -0.0219 [-0.0303, -0.0137] | -0.0133 [-0.0210, -0.0054] | -0.0272 [-0.0360, -0.0188] | -0.0014 |
| smb | e3_rlArep | s53 | 0.1322 | -0.0195 [-0.0263, -0.0138] | -0.0030 [-0.0078, +0.0024] | -0.0243 [-0.0329, -0.0164] | -0.0005 |
| smb | e3_rlArep | greedy+reset | 0.1345 | -0.0170 [-0.0253, -0.0084] | -0.0106 [-0.0163, -0.0046] | -0.0211 [-0.0289, -0.0141] | -0.0010 |
| smb | e3_rlArep | s53+reset | 0.1262 | -0.0159 [-0.0229, -0.0095] | -0.0019 [-0.0057, +0.0023] | -0.0201 [-0.0279, -0.0143] | +0.0004 |
| smb | e3_sftrep | greedy | 0.1555 | -0.0086 [-0.0212, +0.0033] | - | -0.0185 [-0.0301, -0.0087] | +0.0299 |
| smb | e3_sftrep | s53 | 0.1352 | -0.0164 [-0.0253, -0.0091] | - | -0.0245 [-0.0340, -0.0163] | +0.0148 |
| smb | e3_sftrep | greedy+reset | 0.1451 | -0.0064 [-0.0175, +0.0047] | - | -0.0150 [-0.0238, -0.0076] | +0.0272 |
| smb | e3_sftrep | s53+reset | 0.1280 | -0.0141 [-0.0237, -0.0058] | - | -0.0208 [-0.0300, -0.0132] | +0.0121 |

Checks: start checkpoint decoded on the same platform (H100) as the arms (1,394/1,396 tuning greedy lines identical to the stored decode); per-line baseline scores reproduced exactly on pippi; seeds agree in sign where marked in results.md; lines without tuplets improve in every cell (rule D-2026-11-24 holds); outputs inspected (results/hacking/, FINDINGS 06:35Z): no mass deletion, a minority of dense-triplet lines lose all tuplets in every fine-tuned arm including the SFT control.

Cost: about 3-4 H100-hours per RL run on MUSICA Linz (packed 2-3 per card), eval decodes about 0.5 H100-hour per model, scoring on pippi CPUs.

This does not show: results for other starts (s1, s2); behaviour beyond 1,500 steps or at other learning rates / KL weights; whether replay of the original data removes the tuplet collapse (E3); anything on the confirm tier.
