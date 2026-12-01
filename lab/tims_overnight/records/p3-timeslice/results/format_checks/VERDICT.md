Valid. Under recipe "truth -> lmx Linearizer -> LMX -> TS (scripts/tslib.py md5 80e9c9b163d246560a7b2e2f213c40e8) -> LMX -> train/lmx_target.lmx_to_musicxml -> pinned musicdiff",
the TS floor on OLiMPiC scanned tuning is 0.0318 (ed 21233 / 666869, n=1396 lines) vs the LMX floor 0.0318
(ed 21233 / 666869): difference 0 on every line (0 worse, 0 better); target was <= 0.032.
SMB dev2: TS 0.0074 = LMX 0.0074 (n=909, 0 worse, 0 better).
Round trip LMX -> TS -> LMX on every training line: music-exact (musicdiff ed 0 after the Delinearizer) 1.00000 of 14390
olimpic-synthetic-lmx lines and 0.99970 of 156290 rendered-128k-lmx lines (target >= 0.99).
Checks: the stored LMX floor (ed 21233 / 666869) is reproduced exactly by the same script; token-exact share 1288/1396 on tuning, the rest
differ only in backup/forward spelling; no TS line over the 1512-token cap (max 1459).
Cost: CPU only, minutes on pippi.
This does not show: that a model learns TS better than LMX (that is PREREG ts40k); TS costs about 15-25% more tokens per line.
