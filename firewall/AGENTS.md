# firewall/
G6 leakage firewall: work identity, image near-duplicate clusters, transposition-invariant symbolic
fingerprints. Splits are made at cluster level. Run at ingest and before every self-training round.

`pool.py` builds training pools (`data/pools/<name>.jsonl` + `.summary.json`); training reads pools, never ledgers.
- `scans` drops whole books listed in `excluded_source_items.txt`.
- `pdmx` drops PDMX rows of any eval work (`eval/eval_works.jsonl`).
Do not add a pool that bypasses `build()`: its independent re-check refuses to write a pool that still holds an excluded row. Proofs: `ops/proofs.d/G6.tsv`, `tests/test_pool.py`.
`image_check.py` compares every scans-pool page with every eval page image by pHash.
- Exit 1 if any pool page is within REAL_SCAN_THRESHOLD (12) of one.
- The threshold is calibrated on real MZK copies of MusiCorpus test pages. keys.IMG_THRESHOLD (60) came from synthetic renders, and on real scans it flags blank pages.
- A different scan of the same page is not caught by pHash; that needs the embedding key.
`embed_check.py` measures the resnet18 embedding on the scans pool. Result (DECISIONS 2026-10-13): it does not separate real copies from unrelated pages, so it is a measurement tool, not a filter.
