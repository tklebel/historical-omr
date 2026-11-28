Closes #<issue number>

## What ran
<model name(s) as in the score ledger, data, steps, number of random starts, machine, job id>

## Result rows
<paste the ledger rows: model, OMR-NED, test set and lines, scoring-code hash, n>

## Files added
<configs, result files; no weights, logs or environments>

## Checks run
- [ ] CI status green (`ci/tests` on this pull request)
- [ ] run check answered (docs/PROTOCOL.md section 11: every line of the cheap readers has a one-line answer in the issue)
- [ ] score is in `data/eval/tuning_ledger.jsonl`
- [ ] `python -m pytest -q tests` passes
- [ ] `python ops/experiments_table.py --check` prints 0 scored models and 0 run folders without an issue
- [ ] the issue has its Verdict filled, in the section 12 template (valid / under-powered / invalid / not run)

## Verdict (section 12 template; also on the issue)
[verdict]. Under recipe R, at budget B (steps, seeds), [variant] scored X (n=k) vs matched baseline Y (n=k): difference D, interval [a, b], margin M. Checks: 9 pass, 11 pass. Cost: planned P H100-h (measured/inferred), actual A H100-h. This does not show: [...]
