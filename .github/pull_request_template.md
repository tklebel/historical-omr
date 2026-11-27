Closes #<issue number>

## What ran
<model name(s) as in the score ledger, data, steps, number of random starts, machine, job id>

## Result rows
<paste the ledger rows: model, OMR-NED, test set and lines, scoring-code hash, n>

## Files added
<configs, result files; no weights, logs or environments>

## Checks run
- [ ] CI green (GitHub Actions `ci`)
- [ ] score is in `data/eval/tuning_ledger.jsonl`
- [ ] `python -m pytest -q tests` passes
- [ ] `python ops/experiments_table.py --check` prints 0 scored models and 0 run folders without an issue
- [ ] the issue has its Verdict filled
