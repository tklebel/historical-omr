# copista on OLiMPiC scanned tuning-dev (T93, D-2026-11-11-k), 2026-11-11; worker-free, session-run, unaudited (scores computed 2026-11-11T15:0xZ per data/eval/tuning_ledger.jsonl; this file revised 2026-11-14T18:09:20Z after the cold audit)

copista-28m and copista-2m, kobimusic/copisteria v1.3.4 unmodified (eval/run_copista.py, CPU, data/tools/copisteria-venv; 28m and 2m weights as pinned in STATE 2026-10-11). Same 1,396 tuning-dev lines (images from data/eval/olimpic-scanned/manifest.jsonl, tier tuning), own MusicXML outputs scored by the frozen harness (hash 47ede4e5f495926e) with ops/score_tuning_musicxml.py. Sealed tiers not touched. n=1 per model: the pipeline is deterministic (detector, rules, evidence model, Viterbi writer, no sampling), so a repeat gives the same output; stated, not tested here.

| model | pages | placeholders (page with no output, worst-page score) | OMR-NED, all 1,396 lines | ci95 (song-level) | OMR-NED, the 669 lines outside PDMX works |
|---|---|---|---|---|---|
| copista-28m-1.3.4 | 1,396 | 2 | 0.2841 | 0.2412 to 0.3251 | 0.2895 |
| copista-2m-1.3.4 | 1,396 | 1 | 0.3116 | 0.2669 to 0.3543 | 0.3277 |

Next to our rows (same harness, same lines, lower is better): Zeus 0.2494 (n=1), Qwen2.5-VL-7B LoRA 0.2436 (n=3), SMT-256k 0.2548 (n=3), SMT-40k LMX 0.3376 (n=5; table rows not yet like-with-like, see F2). copista-28m is behind Zeus, the 7B and SMT-256k on these single-system lines and ahead of SMT-40k. Its own leaderboard number (0.1643, full IMSLP pages) does not transfer to OLiMPiC systems. Per-line errors: data/eval/results/copista-*/olimpic-scanned.tuning.json.

## PDMX caveat (inference, labelled)
copista's card says its evidence model was trained on 28,000 PDMX scores. 727 of the 1,396 tuning-dev lines (52%) belong to works whose composer+title keys are in PDMX (44 of 72 works; same work-key method as ops/pdmx_overlap.py against PDMX.csv, works from eval/calibration_works.jsonl; page list data/eval/olimpic_tuning_pdmx_overlap_pages.txt). So its tuning-dev score is not a held-out number. The second column (ops/ned_subset.py: sum ed / sum symbols over the 669 other lines, from the same result file, no new ledger row) is not better than the all-lines number (0.2895 against 0.2841; 0.3277 against 0.3116): the overlap does not show up as an advantage here. We did not read copista's training list, so overlap is a possibility, not a measured fact.

## Effect on Part G (D-2026-11-11-k)
Both models are candidates in the tuning ledger, so k went from 5 to 7. The Part G verdict regenerated with the same inputs (docs/reviews/partG_inputs_1110.json): docs/reviews/partG_verdict_1111_k7.json, last line `VERDICT: NO WIN gap,best_of_k,ci,symbol_ratio,hit_max_len` (same as before). Changed fields: k 5 to 7, selection gain 0.03615 to 0.03975, ledger 21 to 23 rows (sha256 cfadf6b95fe6...). Until the signed rows T28, T59, T62 are re-read against the new json, their `--expect docs/reviews/partG_verdict_1110.json` command exits 3 (the ledger grew); use `--expect docs/reviews/partG_verdict_1111_k7.json`. The signed tool is unchanged.

## Audit fixes (2026-11-14T18:09:20Z)
- Dates: the scores date from 2026-11-11 (tuning ledger `scored_at`); the file name carries the T93 due date 11-14.
- Seeds: n=1 per model; the ledger seed field is empty; determinism was not re-run (CPU decode assumed deterministic, not shown).
- ci95: recomputed from the result pages with eval.harness.bootstrap_ci (song-level, 2,000 resamples, seed 0) on 2026-11-14T18:09:20Z: equal to the stored values for both models (28m 0.2412 to 0.3251, 2m 0.2669 to 0.3543).
