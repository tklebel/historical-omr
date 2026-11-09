# Cold audit: Zeus vs Qwen2.5-VL-7B on OLiMPiC scanned (2026-11-09)

Read-only. Nothing scored; recomputation from the stored per-line result JSONs only (scripts in
/tmp/claude-1004/-home-ruggsea/7a5e2a06-d270-4709-886e-a565755d9be1/scratchpad/{recomp,ph,pair,splits}.py).

## Verdicts
- Zeus tuning-dev 0.2503 [0.206, 0.293]: CONFIRMED (number, CI, 1,396 lines, 100 songs, 7 placeholders).
- Zeus confirm 0.2534 [0.214, 0.293]: CONFIRMED as a number; one ledger look. QUALIFIED as "Zeus's test split": 80 of the 100 test songs (20 left out by eval/ingest_calibration_olimpic.py:77-79), so not comparable to the paper's test number; no reproduction check of Zeus exists in data/eval/baselines.jsonl.
- 7B LMX seed 0 tuning-dev 0.2385 [0.192, 0.286]: CONFIRMED as a number (16 placeholders). QUALIFIED as a comparison: it is the 2nd-best of 3 seeds (0.2385 / 0.2314 / 0.3617, mean 0.2772, n=3); trained on 8,000 lines (675 scores), not 14,390.
- Split claims: CONFIRMED by score id (tuning 100/100 songs in Zeus dev, confirm 80/80 in Zeus test, 14,390 pool lines = 1,093 scores all in Zeus train; the 7B's actual 8,000 lines reproduce data_ids_sha 9e34c9dc..., 675 scores, all train).
- "No confirm number of OUR models exists": FALSE as worded. confirm_access.jsonl rows 1-4 hold two scored confirm looks of our models: stage1b.pdmx.n32000 0.7606, stage1c.pdmx.n8000.page 0.8051. True only for the 7B.

## Recomputed
| row | NED recomputed | song CI (seed 0, 2,000) | lines | songs | placeholders |
|---|---|---|---|---|---|
| Zeus tuning | 0.2503 | [0.206, 0.293] | 1396 | 100 | 7 |
| Zeus confirm | 0.2534 | [0.214, 0.293] | 1076 | 80 | 6 |
| 7B s0 tuning (rescore, hash 6150e6e2) | 0.2385 | [0.192, 0.286] | 1396 | 100 | 16 |
| 7B s1 / s2 tuning (old hash) | 0.2314 / 0.3617 | - | 1396 | - | 10 / 325 |

Paired song bootstrap, 7B minus Zeus (same 100 songs, 4,000 resamples): s0 -0.0118 [-0.041, +0.022]; s1 -0.0189 [-0.049, +0.019]; s2 +0.111 [+0.070, +0.155]. Leave-one-song-out (s0): delta stays in [-0.024, -0.006]. Songs where the 7B is better: s0 69/100, s1 68/100, s2 30/100 (exploratory, not the preregistered metric).

## Issues (file:line)
1. CI method: correct. eval/harness.py:486-505 resamples whole songs; manifest song == score id in source_filename for all 2,472 rows.
2. Placeholders: eval/harness.py:70,398-402 write an unparseable file; musicdiff gives ed = numsyms = gt symbols, so the line NED is 1 (maximal), not dropped. But a placeholder carries only gt symbols in the pooled denominator, while a real line carries gt + predicted symbols (eval/harness.py:481-483), so it weighs about half a full-length wrong line. Effect: with placeholders counted as full-length wrong lines, 7B 0.2451 vs Zeus 0.2526 (delta -0.0075); dropped, 0.2319 vs 0.2481 (delta -0.016); as scored, -0.0118. Net: a small penalty for the 7B against dropping, a small (0.004) advantage against full weighting. Not decisive either way.
3. Strict conversion: train/predict_smt.py:114 calls lmx_to_musicxml(strict=True); train/lmx_target.py:63-64 turns ANY token error into a whole-line placeholder. The OLiMPiC authors' Delinearizer (byte-identical copy in data/tools/lmxenv, checked against data/raw/git/olimpic-icdar24/app/linearization) is lenient by default. This is harsher than the authors' path for both models; it costs the 7B more (16 vs 7 lines on s0; 325 lines on s2, 194 of them "token not in vocabulary"). The s2 = 0.3617 and so the n=3 mean are mostly this rule.
4. Zeus decode fidelity (train/predict_external.py:37-50, OmniOMR zeus package): height 192 read from the model options.json (matches the 2024 training), greedy decoding with max length 700 (same as olimpic-icdar24/zeus/zeus.py:302-321), no threshold transform (as in the README test command), width cap 1500 never binds (widest line 1,123 px at height 192), images are the raw PNG bytes of the OLiMPiC scanned tar. 0/1,396 tuning lines hit max length, 2/1,076 confirm. I find no setup error that would make Zeus look worse, apart from issue 3. Not proven: no reproduction of a published Zeus number (cheapest clean check: the synthetic-test split SER from the paper, which touches no tier of ours).
5. TEDn on the confirm tier is running outside the ledger (eval/tedn.py:62-85, pid 318894, started this morning): a second confirm number for Zeus that confirm_access.jsonl does not record. Harmless for a baseline, but the ledger no longer lists every confirm number; record it or stop it.
6. Tuning-dev is not neutral ground: about 59 result dirs were scored on olimpic-scanned tuning, including the format table that chose LMX. Our 7B row carries project-level selection on this set; Zeus's carries only its authors' dev monitoring (options.json: 500 epochs, dev every 10, weights saved at the end; the run name c2a-e500 suggests a hyperparameter search we cannot see). Both somewhat optimistic; ours more.
7. 7B decode batch: 0.2385 comes from a mixed batch-16/batch-4 decode; the all-batch-4 decode is 0.2400 (data/eval/results/vlm.a3.lmx.allbs4). The harness hash covers the SMT decode batch, not the VLM one.
8. Records: STATE.md:14 is stamped 11:30Z and STATE.md:21 14:5xZ, both after the clock (11:06Z at audit time).

## The one-sentence claim
"7B and Zeus are at the same level at n=1" is the right direction, but it hides the other two seeds. Corrected:
"On OLiMPiC scanned dev (1,396 lines, 100 songs), Qwen2.5-VL-7B LoRA (LMX, 8,000 synthetic lines) scores OMR-NED 0.2385 and 0.2314 on two seeds, against 0.2503 for the released Zeus (paired song CIs of the difference include 0); the third seed scores 0.3617 because 325 of its lines fail strict LMX conversion, so the 3-seed mean, 0.2772 (n=3), is worse than Zeus."
To claim more: (a) fix the conversion rule once (lenient as the authors, or strict, written in PLAN) and rescore all 3 seeds plus Zeus on tuning; (b) report the 3-seed paired CI against Zeus (and the seed spread); (c) reproduce one published Zeus number on a split we do not hold out; (d) only then spend a listed confirm look on one preregistered 7B checkpoint against Zeus's 0.2534 on the same 80 songs.
