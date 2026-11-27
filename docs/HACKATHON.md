# Hackathon plan (2026-11-30 to 2026-12-01)

Written 2026-11-27. Sources: `supervisor/reviews/omr-hackathon-memo-fable-20261124.md`, `omr-old-scans-sota-plan-fable-20261124.md` (in `~/claude-code-config`), the progress page https://claude.ai/artifact/NRZD5ycjMJrvM2CgXyeLEB, `docs/EXPERIMENTS.md`, `docs/DATA.md`.

## Goal
The best result on old, damaged scans of printed music. We measure on one set: OLiMPiC scanned, "tuning" part, 1,396 piano lines. The score is OMR-NED (edit distance between predicted and true score, 0 is perfect, lower is better). The bar to beat is homr 0.7.1, an open-source program, at 0.2016 (n=1). We do not yet beat it, and we do not claim to.

## Starting point
Our best own model so far is the SMT trained with scan-style damage on the page list from a paper (a small image-to-text model, 10.9 million parameters), named `beat1.agepaper.s0`.
- Score: 0.2249 OMR-NED on the tuning part, n=1 (95% interval 0.1843 to 0.2646). Two more random starts are queued; this number moves when they finish. The comparison: homr 0.7.1 0.2016, our 7B model 0.2436 (n=3), SMT without damage 0.2548 (n=3).
- Saved weights: `data/models/linz_runs/beat1.agepaper.s0/last.pt` (with `manifest.json`), on artemis in `/data/nfs/datasets/historical-omr/models/linz_runs/`.
- The commands that produced the 0.2249 row (decode needs one GPU; scoring runs on CPU). Copy the run folder first, because both commands write into it, and use a new model name so that the ledger row maps to your issue:
```
cp -r data/models/linz_runs/beat1.agepaper.s0 /scratch/$USER/hack.s0
python train/predict_smt.py decode /scratch/$USER/hack.s0 olimpic-scanned tuning
python train/predict_smt.py score  /scratch/$USER/hack.s0 olimpic-scanned tuning hack.<issue>.repro 0
```
The score command prints one JSON line (`omr_ned`, `ci95`, `n_pages` 1396). Decoding with the same weights and settings should give 0.2249 again; if it does not, say so in your issue. Training needs the cluster and is not part of these tasks; ask Ruggero for access. Setup of the Python environment: README, "Run the main things".

## Tasks (each is an open issue labelled `hackathon`, one person, about one day)
| issue | task | data | expected result |
|---|---|---|---|
| #50 | Read long lines in two pieces, cut at a barline | tuning long third, saved SMT | table: uncut, uncut with header strip, cut and joined; OMR-NED, n |
| #51 | Restyle the OLiMPiC training lines in 4 to 6 engraving styles (CPU) | `data/datasets/olimpic-synthetic-lmx`, MuseScore 3.6.2 | new line set, counts per style, leak check result |
| #52 | Compare damaged renders with the real scans: ink width, staff gap, contrast (CPU) | 200 tuning lines against 200 damaged renders | table of three measures, mean and spread |
| #53 | Bar-sum rescoring of the beam | saved SMT, `train/beam_decode.py` | OMR-NED with and without, n lines changed |
| #54 | Measure the data loader alone | `data/datasets/rendered-128k-lmx` | lines per second for 1, 4, 8 workers against the card's step rate |
| #55 | Decode epoch 12 of the retrained homr transformer on 200 lines | `data/homr_clean` (after the Linz jobs end) | OMR-NED next to epoch 6 (0.1438) |
| #56 | Valid-parse rate on 200 pool scans | `data/pools/scans.jsonl` | "parsed N of 200" and the three most common failures |

How to work: file or take the issue, branch `exp/<issue>-<name>`, pull request with "Closes #N" (README, "How we work"). Name any new scored model `hack.<issue>.<name>`.

## What a finished task hands in
A pull request that says "Closes #N" and adds: the result files (a small table or script output under `results/` or in `docs/`), the new score row copied from `data/eval/tuning_ledger.jsonl` if the task scores a model, and a filled "Verdict" in the issue (what you found, in one sentence with the numbers and n). The pull request is merged when the score is in the ledger and `python -m pytest -q tests` passes.

## Where to start, and who has what
- No cluster needed: #52 and #54 (CPU). Start with one of these if you have no GPU yet.
- One GPU, under two hours each: #50, #53, #56. After the Linz jobs end: #55 (CPU decode) and #51 (CPU, a long render).
- Take an issue by assigning yourself on its GitHub page; the assignee field is the list of who has what. Do not start an issue someone holds.
- When and where: 2026-11-30 and 2026-12-01. The place and the hours are not recorded here; Ruggero will tell you.

## Words used above
- **Line**: one picture of one system (one or two staves), with its true score written as text.
- **Tuning part, long third**: the 464 longest of the 1,396 tuning lines (longest by number of symbols in the true score).
- **Beam**: beam search; the decoder keeps several candidate outputs for a line instead of one.
- **`--recipe olimpic-synthetic-lmx:1`**: the training set `data/datasets/olimpic-synthetic-lmx`; the `:1` is its share (all of it).
- **Round A, B, C**: three planned sets of runs. A: five first runs that each change one thing, one random start each (done except one decode). B: combine what worked. C: three random starts of the B winner, then one look at the confirm part. Details: issue #42.
- **OMR-NED, kern, LMX**: see README and `docs/DATA.md`.

## Nobody may touch
- The confirm and sealed test sets (`data/eval/*` tiers other than tuning): each is opened once, for a final model, by Ruggero's decision.
- `eval/harness.py` and the converters it lists: the scoring-code hash `47ede4e5f495926e` is stored with every result, and a change orphans them all.
- Data leaving artemis, and any upload to Hugging Face: only with Ruggero's word.
- Anything on the cluster that is not your own job: the account is shared; never cancel by user name.
