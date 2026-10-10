# Rules for workers fixing guarantees (2026-10-10)
Repo: /data/nfs/ruggsea/historical-omr. Plan: docs/PLAN_v2.md Part A. Audit: docs/audit_2026-10-10_guarantees.md.
Python: /data/nfs/ruggsea/historical-omr/.venv/bin/python (3.12; do not install packages unless your brief says so,
and then only with `uv pip install` after `source .venv/bin/activate`).

1. Touch ONLY the files named in your brief (your module(s), your tests/test_gN_*.py, your ops/proofs.d/GN.tsv).
   Other workers are editing the other guarantees at the same time. Do not edit STATE.md, other modules, ops/*.sh.
   Do not git commit or push; the session owner commits after re-verifying.
2. For every bug: first write a test that FAILS on the current code (run it, see it red), then fix, see it green.
3. For every audited "missed break" and every new check: add a row to ops/proofs.d/GN.tsv
   (tab-separated: guarantee, file, sed expression, test file) and run it with
   `ops/mutate.sh <file> '<sed>' <tests>`; it must print RED. A sed that prints "DID NOT APPLY" is not a proof.
   Re-run ALL rows of your GN.tsv at the end; every row must be RED.
4. Research-grade code: short, clear, no frameworks, no try/except around everything, fail loudly.
   Keep each module under ~500 lines.
5. Never kill processes by name (no pkill/killall). Tests use temp dirs (OMR_DATA), never the real data/.
6. Network: only through ingest/polite.py, only hosts in registry/allowed_hosts.txt, 1 request/s per host.
7. Final reply (<= 25 lines): what you fixed, which items you could NOT do and why, the exact pytest summary
   line for your test file, and the RED/GREEN output lines of all your GN.tsv rows (pasted, not retyped).
