# F2: the four output formats at 8,000 lines, one lane, one harness hash, n=5 each (ledger row F2/T82, issue #37, D-2026-11-11-j); session-run, unaudited

OMR-NED on OLiMPiC scanned tuning-dev (1,396 lines, 100 songs), lower is better, harness hash 47ede4e5f495926e for every row (the three non-LMX families were rescored under it on 2026-11-11, one batch; the earlier scores are kept next to each run as score.olimpic-scanned.tuning.pre47ede.json). SMT from scratch, 8,000 OLiMPiC synthetic lines, 40,000 steps x 16, constant lr 1e-4, Linz H100 (manifests: jobs 185016-18, 185413-16, 183964-5, 188922-3; nodes n30xx), seeds 0-4. sd is the sample sd over the 5 seeds.

| format | model name in the ledger | vocabulary | n | mean OMR-NED | sd | per seed 0-4 |
|---|---|---|---|---|---|---|
| LMX | format2.olimpic8k.lmx.lenient | LMX | 5 | 0.3396 | 0.0161 | 0.3592, 0.3487, 0.3165, 0.3334, 0.3402 |
| kern then LMX | f2.kernlmx.407 | 407 | 5 | 0.3702 | 0.0227 | 0.3925, 0.3501, 0.3965, 0.3502, 0.3619 |
| kern+sep+LMX | f2.both.407 | 407 | 5 | 0.3951 | 0.0200 | 0.4230, 0.3726, 0.4001, 0.3791, 0.4005 |
| kern | f2.kern.v226 | 226 | 5 | 0.4442 | 0.0069 | 0.4441, 0.4404, 0.4549, 0.4453, 0.4364 |

Reading by the preregistered rule (a format is better when its mean is lower by more than the larger sd of the pair; the Part G pair rule has not been run on these pairs, that is F4): LMX over kern then LMX: gap 0.0306 against larger sd 0.0227, better. Kern then LMX over kern+sep+LMX: gap 0.0249 against 0.0227: THIN, by the mean-gap rule this is a marginal call, not a ranking win (sd from 5 seeds is itself noisy). Kern+sep+LMX over kern: 0.0491 against 0.0200, better. Order by mean: LMX < kern then LMX < kern+sep+LMX < kern, the order the first hel-era table had. Hardware, lane and vocabulary are now the same inside each row, so the hel-vs-Linz question of about 0.02 (D-2026-11-08-a) is moot for this table; the hel-era rows (kern then LMX 0.3564, kern+sep+LMX 0.3766, kern 0.4425, n=3) stay as separate rows and are not mixed in.

Cost (training only, from train.log, H100-h per run): kern 1.06 to 1.18, kern then LMX 1.06 to 1.08, kern+sep+LMX 1.16 to 1.17; 6 new runs about 6.7 H100-h. Tokens and FLOPs per run: not yet generated (train/compute_table.py, F4).

## Effect on Part G
The 15 rescoring rows added three candidate models to the tuning ledger: k 7 to 10, 23 to 38 rows (sha256 324dde24...). Part G regenerated with the same inputs: docs/reviews/partG_verdict_1111_k10.json, last line `VERDICT: NO WIN gap,best_of_k,ci,symbol_ratio,hit_max_len` (unchanged); selection gain 0.03975 to 0.04324. `--expect docs/reviews/partG_verdict_1111_k10.json` exits 0 for the current ledger; the k=5 and k=7 jsons now exit 3.

## Paired per-line interval (session tool ops/paired_format.py, not the signed Part G tool; run 2026-11-11)
Per line, ed and numsyms pooled over the 5 seeds of each family; difference of the pooled OMR-NEDs, 95% interval from 2,000 bootstrap resamples of whole songs (100 songs, same songs for both families, seed 0). Negative = first family lower = better. It resamples songs, not training runs, so it does not carry the seed-to-seed spread of training.
| A | B | pooled NED A | pooled NED B | A minus B | 95% interval |
|---|---|---|---|---|---|
| LMX | kern then LMX | 0.3397 | 0.3705 | -0.0308 | -0.0410 to -0.0208 |
| kern then LMX | kern+sep+LMX | 0.3705 | 0.3950 | -0.0245 | -0.0373 to -0.0117 |
| kern+sep+LMX | kern | 0.3950 | 0.4442 | -0.0492 | -0.0625 to -0.0355 |
The interval of the middle pair excludes 0 on the song resampling, while the mean-gap rule over training seeds calls it thin; the table words it as thin.

## F3: 256,000 steps (issue #38, 2026-11-11, Linz H100, n=3 each, harness 47ede4e5f495926e, tuning-dev 1,396 lines, unaudited)

Same 8,000 OLiMPiC synthetic lines and recipe as F2; only steps 40,000 to 256,000. OMR-NED (lower is better), mean over seeds 0-2 (sd):
LMX 0.2548 (0.0147; existing smt.matched.lmx.256k, scored 11-10), kern then LMX 0.2601 (0.0046), kern+sep+LMX 0.2518 (0.0057), kern 0.3462 (0.0188).
Per seed: kern 0.3277 / 0.3653 / 0.3455; kern then LMX 0.2649 / 0.2557 / 0.2597; kern+sep+LMX 0.2563 / 0.2536 / 0.2454. Failed conversions (3 seeds): kern 3, kern then LMX 0, kern+sep+LMX 5.
Paired per-line song-level bootstrap (ops/paired_format.py, session tool; 100 songs): LMX minus kern then LMX -0.0051 [-0.0154, +0.0047]; kern then LMX minus kern+sep+LMX +0.0084 [-0.0062, +0.0217]; LMX minus kern+sep+LMX +0.0033 [-0.0109, +0.0170]; kern+sep+LMX minus kern -0.0944 [-0.1122, -0.0751].
Reading (n=3 seeds each at 256,000 steps; n=5 at 40,000): three LMX-ending formats within noise at 256,000 steps (every interval contains 0; gaps below the larger sd); LMX best at 40,000 steps; kern alone worse at both lengths. Two training lengths are two points, not a trend.
Compute (belongs in the compute table, not in results). Cost per run (manifests): LMX-ending kern+sep+LMX 6.40-6.43 H100-h, kern then LMX 5.89-5.90, kern 5.83-5.85; nine runs 54.4 H100-h (projection 58-65). Jobs 189161-189169; checkpoints stay on Linz /scratch.
Part G regenerated once after scoring: partG_verdict_1111_k13.json, k 13, ledger 47 rows (sha256 9263d23b...), SMT-256k vs 7B still NO WIN (selection gain 0.0456); --expect exit 0.
