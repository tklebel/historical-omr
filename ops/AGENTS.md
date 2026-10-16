# ops/
G12 heartbeat, budget ledger reports, loop helpers. Status lines always say "as of T over window W".
- hf_gate_probe.py: the only way to check a gated HF repo's access (asks for the largest file; a README or LICENSE read proves nothing).
- ops/board.py: one number per call (books/pages per library from the ledgers, GB from the budget cache, stored test OMR-NED) for the trainboard spec trainboard/collector/specs/historical-omr.yaml. Read-only; never walks the image tree.
