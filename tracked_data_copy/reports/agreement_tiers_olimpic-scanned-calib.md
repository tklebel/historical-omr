# Agreement-selected labels on olimpic-scanned-calib

Label = output of the first teacher. Lines ranked by distance to the second teacher (most agreeing first); NED of the label against the human answer, pooled, 95% bootstrap CI (2,000, seed 0). 2308 lines common to every pair; dropped by musicdiff (no pair distance): olimpic-copista-28m vs olimpic-copista-2m 2; olimpic-copista-28m vs olimpic-audiveris 2.

| pair | lines | Spearman(pair distance, label NED) | top 10% | top 25% | top 50% | top 100% |
|---|---|---|---|---|---|---|
| olimpic-copista-28m vs olimpic-copista-2m | 2308 | 0.558 (0.525-0.591) | 0.129 (0.098-0.167), n=231 | 0.126 (0.107-0.147), n=577 | 0.149 (0.135-0.166), n=1154 | 0.270 (0.257-0.284), n=2308 |
| olimpic-copista-28m vs olimpic-audiveris | 2308 | 0.424 (0.386-0.463) | 0.139 (0.105-0.178), n=231 | 0.134 (0.117-0.153), n=577 | 0.139 (0.127-0.151), n=1154 | 0.270 (0.256-0.284), n=2308 |
