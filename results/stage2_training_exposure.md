# Training exposure beside the Stage 2 scores (T70, written by hand 2026-11-11 from docs/reviews/training_exposure_1110.md)

Leak gate v1c, any-match, run over each model's training lines. N of M training lines that match an eval answer (non-formula trigger in brackets). OMR-NED scores are in stage2_format_table.md (seed counts there).

| model | training lines | match an eval answer |
|---|---|---|
| SMT-256k (3 seeds), Qwen2.5-VL-7B LoRA (3 seeds), olmOCR-2-7B (1 seed), SMT-40k (all formats, 3 to 5 seeds) | 8,000 OLiMPiC synthetic | 122 of 8,000 (1 of 8,000) |
| Zeus, authors' training set as published | 14,390 | 588 of 14,390 (45 of 14,390) |

SMT-256k and the 7B have the same 122, so neither side of that comparison is exposed more than the other. The cold reader recomputed all four numbers (audit T63 20261111). Most matches are repeating figures (see L-2026-11-11-b).
