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

**Corrected 2026-10-10 ~09:45Z.** The first version of this note blamed their older library versions. That was
wrong: tested directly, both stacks behave identically.

The cause is a bug in Transcoda's scorer, `src/evaluation/omr_ned.py::_ensure_kern_header` (line 358). For kern
without a `**kern` header it builds the header AND the `*-` terminator from the spine count of the FIRST line.
On pages where voices split (`*^`) and are still split at the end, the terminator has too few spines; the parser
then returns an empty score. That happens to the **ground truth** of 33 of the 112 pages (and one prediction), so
those pages score NED 100 whatever the model wrote: 33 of the 34 pages clamped at 100 have GT size 0.

Proof (data/runs/issue4/gtparse2.py, run under BOTH stacks: music21 9.9.1 / musicdiff 5.0.2 / converter21 3.5.0
and music21 10.5.0 / musicdiff 5.1 (efficient-musicdiff@646bef94) / converter21 4.0.2, same output in both):
page 1 GT notation size 0 with `_ensure_kern_header`, 1873 with the end-aware `ensure_humdrum_document` from
their own `src/benchmark/conversion.py`; pages 3, 6, 11, 15 likewise; page 0 (no open split) 2112 either way.
The reference reads as empty on 34 pages in all: the 33 scored 100, plus page 52, whose prediction is also empty, so it scores 0 instead. With the end-aware helper, 0 of these 34 references are empty. Our glue (eval/run_issue4.py) uses the
end-aware helper, which is why our harness parses them. 70 of 112 pages give identical ED and symbol counts.

Page 52 is degenerate in both: theirs reads both sides empty (scores 0), ours scores ED = all 1255 symbols as
"entire staff insert/delete". Not yet inspected.

## Consequence

- Published Transcoda numbers on Polish are inflated by about a third of pages counted as total failures by a
  header-completion bug in their scorer, so the bar to beat on this set under our harness is **52.40**, not 65.76. The same check must be
  run for every competitor number we compare against: rescore their outputs with our harness, never compare to
  a published number from a different scorer.
- Worth telling the Transcoda authors (one-line fix: build the terminator from the last line's spine count).
- Our own harness must refuse a reference that parses to 0 symbols instead of scoring it (G9 follow-up).

Evidence: data/runs/issue4/ (raw predictions, their summary.json, per-page decomposition decompose_rows.json and
the script decompose.py), data/eval/results/transcoda-59M-greedy-issue4/, eval/run_issue4.py.
