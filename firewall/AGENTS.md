# firewall/
G6 leakage firewall: work identity, image near-duplicate clusters, transposition-invariant symbolic
fingerprints. Splits are made at cluster level. Run at ingest and before every self-training round.

`pool.py` builds training pools (`data/pools/<name>.jsonl` + `.summary.json`); training reads pools, never ledgers.
- `scans` drops whole books listed in `excluded_source_items.txt`.
- `pdmx` drops PDMX rows of any eval work (`eval/eval_works.jsonl`).
Do not add a pool that bypasses `build()`: its independent re-check refuses to write a pool that still holds an excluded row. Proofs: `ops/proofs.d/G6.tsv`, `tests/test_pool.py`.
