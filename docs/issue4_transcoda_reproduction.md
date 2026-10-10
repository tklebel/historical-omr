# Issue #4 — Transcoda-59M greedy on the Polish historical scans (2026-10-10)

Data: HF btrkeks/polish-scores @55428225335e, 112 pages (the Transcoda README says 102; the published number is
on their copy). Model: HF btrkeks/transcoda-59M-zeroshot-v1 @b529f8aa5d99, .ckpt sha256 3ce7387b... (README says
65512df8...; mismatch unexplained). Code: github.com/btrkeks/transcoda @d4e2e687, run unmodified on CPU,
greedy, max 2048 tokens, repetition penalty 1.1, 62.5 min wall. One run (n=1; greedy decoding is deterministic).

## Numbers (OMR-NED x100, lower is better, 112 pages)

| scorer | how pages combine | OMR-NED |
|---|---|---|
| published (paper Table 3b / repo README) | mean of per-page, clamped at 100 | 65.76 |
| their scorer, our run (summary.json) | mean of per-page, clamped at 100 | 67.42 |
| their scorer, same per-page terms | mean per page, no syntax-fix penalty, no clamp | 65.94 |
| their scorer, same per-page terms | pooled (sum ED / sum symbols) | 60.18 |
| **our frozen harness** (hash d1709b9dcd54dc5f) | pooled | **52.40** (95% CI 48.03-56.56) |

CER (their scorer): 31.48 vs published 33.18.

**Reproduction: yes, on their own scorer** — 67.42 vs 65.76, inside the 3.0 tolerance fixed in the issue.

## Why our harness reads 52.40

Their stack (music21 9.9.1, upstream musicdiff 5.0.2, converter21 3.5.0, from their uv.lock) parses the
**ground-truth** kern of 33 of the 112 pages to zero symbols. Those pages then score NED 100 whatever the model
wrote: 33 of the 34 pages clamped at 100 have GT size 0 (one has prediction size 0). Our stack (music21 10.5.0,
efficient-musicdiff@646bef94, converter21 4.0.2) parses them; e.g. page 101 GT is ordinary 2-spine kern and the
prediction scores ED 106 over 2461 symbols under our harness, vs 1223/1223 under theirs. 70 of 112 pages give
identical ED and symbol counts under both stacks.

Page 52 is degenerate in both: theirs reads both sides empty (scores 0), ours scores ED = all 1255 symbols as
"entire staff insert/delete". Not yet inspected.

## Consequence

- Published Transcoda numbers on Polish are inflated by about a third of pages counted as total failures by a
  scorer bug, so the bar to beat on this set under our harness is **52.40**, not 65.76. The same check must be
  run for every competitor number we compare against: rescore their outputs with our harness, never compare to
  a published number from a different scorer.
- Not yet checked: whether the 33 empty GT parses come from music21 9.9.1, musicdiff 5.0.2 or converter21 3.5.0.

Evidence: data/runs/issue4/ (raw predictions, their summary.json, per-page decomposition decompose_rows.json and
the script decompose.py), data/eval/results/transcoda-59M-greedy-issue4/, eval/run_issue4.py.
