# Hackathon plan (2026-11-30 to 2026-12-01)

Written 2026-11-27. Sources: the progress page https://claude.ai/artifact/NRZD5ycjMJrvM2CgXyeLEB, `docs/EXPERIMENTS.md`, `docs/DATA.md`.

## Goal
The best result on old, damaged scans of printed music. We measure on one set: OLiMPiC scanned, "tuning" part, 1,396 piano lines. The score is OMR-NED (edit distance between predicted and true score, 0 is perfect, lower is better). The bar to beat is homr 0.7.1, an open-source program, at 0.2016 (n=1). We do not yet beat it, and we do not claim to.

## What we have to beat

<!-- GEN:beat -->
What we have to beat (generated from the score ledger, same test as the README: OLiMPiC scanned, tuning part, 1,396 lines, OMR-NED, lower is better). Our starting point is the row `beat1.agepaper.s0` in table B of the README, 0.2249 (n=1).

| model | who made it | OMR-NED | runs (n) | scoring-code hash | training data contained our test songs? | licence | issue |
|---|---|---|---|---|---|---|---|
| [homr](https://github.com/liebharc/homr) 0.7.1 (as released; 1 of 1,396 images crashed or empty, scored as 1.0) | homr project (github.com/liebharc/homr) | 0.2016 | 1 | 47ede4e5 | not checked (its released nets' training data was not read) | AGPL-3.0 | #44 |
| [homr](https://github.com/liebharc/homr) main branch, weights 566 | homr project | 0.1274 | 1 | 47ede4e5 | yes: trained on data that contains our test songs | AGPL-3.0 | #44 |
| [homr](https://github.com/liebharc/homr) main branch, weights 588 | homr project | 0.1248 | 1 | 47ede4e5 | yes: same | AGPL-3.0 | #44 |
| [copista-28m](https://huggingface.co/kobimusic/copista-28m) as released | kobimusic | 0.2841 | 1 | 47ede4e5 | not checked: its PDMX training data overlaps 45 of our 64 Lieder works (L-2026-11-11-c); OLiMPiC lines not checked | Apache-2.0 | #24 |
| [copista-28m](https://huggingface.co/kobimusic/copista-28m), extra part dropped | kobimusic, our input variant | 0.2085 | 1 | 47ede4e5 | not checked (same as above) | Apache-2.0 | #43 |
| [copista-28m](https://huggingface.co/kobimusic/copista-28m), input cropped | kobimusic, our input variant | 0.2459 | 1 | 47ede4e5 | not checked (same as above) | Apache-2.0 | #43 |
| [copista-2m](https://huggingface.co/kobimusic/copista-2m) as released | kobimusic | 0.3116 | 1 | 47ede4e5 | not checked (same as above) | Apache-2.0 | #25 |
| [Zeus](https://github.com/ufal/olimpic-icdar24) (OLiMPiC authors' model), older scoring-code hash | UFAL, Charles University (OLiMPiC authors) | 0.2503 | 1 | 6150e6e2 | not checked: trained on the OLiMPiC train split; our lines come from its dev and test splits | CC BY-SA | #36 |
| [Zeus](https://github.com/ufal/olimpic-icdar24), current scoring code (lenient) | UFAL, Charles University (OLiMPiC authors) | 0.2494 | 1 | 47ede4e5 | not checked (same as above) | CC BY-SA | #36 |
| [oemer](https://github.com/BreezeWhite/oemer) 0.1.8 (265 of 1,396 images crashed or empty, scored as 1.0) | BreezeWhite (github.com/BreezeWhite/oemer) | 0.9108 | 1 | 47ede4e5 | not checked | MIT | #44 |

The two `oracle` rows in the ledger are not models: they are the true answers written in a format, converted back and scored, so they show the floor the format alone costs (LMX 0.0318, kern 0.1062).
<!-- /GEN:beat -->

Linked names are models from other groups (links in `docs/links_checked.tsv`, kind and check date there).

Status of our best model (updated 2026-11-28): the three-start answer for scan damage (two more random starts, jobs 229208 and 229209) is expected the evening of 11-29, from the shared queue. Until it is in, the 0.2249 is one start and no claim depends on it.

Note on our 7B run at height 512 (S4): when scored it is decoded at mixed batch sizes (first 1,136 lines batch 4, the rest batch 1); the 7B control was decoded at batch 4. The stage 1b scores (more-data question, hash a54b911a7e2d358b, no run folder here, not rescorable) are never compared with current scores.

## Starting point
Our best own model so far is the SMT trained with scan-style damage on the page list from a paper (a small image-to-text model, 10.9 million parameters), named `beat1.agepaper.s0`.
- Score: 0.2249 OMR-NED on the tuning part, n=1 (95% interval 0.1843 to 0.2646). Two more random starts are queued; this number moves when they finish. The comparison: homr 0.7.1 0.2016, our 7B model 0.2436 (n=3), SMT without damage 0.2548 (n=3).
- Saved weights: `data/models/linz_runs/beat1.agepaper.s0/last.pt` (with `manifest.json`), in the lab's shared dataset folder `/data/nfs/datasets/historical-omr/models/linz_runs/` (unix group `cs2`).
- The commands for the 0.2249 row. Decoding needs one GPU (the lab GPUs belong to other people's work: ask first); everything after it runs on CPU. Copy the run folder first, because the commands write into it. A colleague cannot write the shared ledger, so you score with the no-ledger route; the owner makes ledger rows.
```
mkdir -p /scratch/$USER && cp -r data/models/linz_runs/beat1.agepaper.s0 /scratch/$USER/hack.s0
python train/predict_smt.py decode  /scratch/$USER/hack.s0 olimpic-scanned tuning       # GPU: predictions as text
python train/predict_smt.py convert /scratch/$USER/hack.s0 olimpic-scanned tuning       # CPU, about 15 s: text to MusicXML files
python ops/score_manifest.py data/eval/olimpic-scanned/manifest.jsonl /scratch/$USER/hack.s0/pred/olimpic-scanned.tuning --tier tuning   # CPU, about 90 s
```
The last command prints `OMR-NED 0.2249... on 1396 lines (manifest scorer: no ledger row, not a result)`. Decoding with the same weights and settings should give 0.2249 again; if it does not, say so in your issue. Without a GPU you can still run the last two commands on the stored predictions of the run (`data/runs/beat1.agepaper.s0/pred`, ask the owner for a copy) and get the same number. Training needs the cluster and is not part of these tasks; ask Ruggero for access. Setup of the Python environment: README, "Run the main things".

## What you can do without a GPU, and what needs one
No GPU is offered to colleagues for the hackathon. CPU-only work: reading and scoring stored predictions (`predict_smt.py convert`, `ops/score_manifest.py`), labels and data lists, tests, analysis, measurements on the shared data, rendering. Decoding a model and training need a GPU: for those tasks you write the exact command in the issue and the owner queues it as a Linz job (free idle queue; it can take a day). The last column of the task table says which kind each task is. A hackathon score you produce is "manifest scorer, no ledger row, not a result" until the owner makes the ledger row.

## Tasks (each is an open issue labelled `hackathon`, one person, about one day)
| issue | task | data | expected result | GPU? |
|---|---|---|---|---|
| #50 | Read long lines in two pieces, cut at a barline | tuning long third, saved SMT | table: uncut, uncut with header strip, cut and joined; OMR-NED, n | needs an owner-run Linz job (post the exact command in the issue; the owner queues it) |
| #51 | Restyle the OLiMPiC training lines in 4 to 6 engraving styles (CPU) | `data/datasets/olimpic-synthetic-lmx`, MuseScore 3.6.2 | new line set, counts per style, leak check result | CPU-only |
| #52 | Compare damaged renders with the real scans: ink width, staff gap, contrast (CPU) | 200 tuning lines against 200 damaged renders | table of three measures, mean and spread | CPU-only |
| #53 | Bar-sum rescoring of the beam | saved SMT, `train/beam_decode.py` | OMR-NED with and without, n lines changed | needs an owner-run Linz job (post the exact command in the issue; the owner queues it) |
| #54 | Measure the data loader alone | `data/datasets/rendered-128k-lmx` | lines per second for 1, 4, 8 workers against the card's step rate | CPU-only |
| #55 | Decode epoch 12 of the retrained homr transformer on 200 lines | `data/homr_clean` (after the Linz jobs end) | OMR-NED next to epoch 6 (0.1438; on these 200 easy lines homr 0.7.1 scores 0.1895: never compare it with the 1,396-line 0.2016) | needs an owner-run Linz job (post the exact command in the issue; the owner queues it) |
| #56 | Valid-parse rate on 200 pool scans | `data/pools/scans.jsonl` | "parsed N of 200" and the three most common failures | needs an owner-run Linz job (post the exact command in the issue; the owner queues it) |
| #58 | Score the public [SMT++ fp-grandstaff](https://huggingface.co/PRAIG/smt-fp-grandstaff) model on the tuning part | HF [PRAIG/smt-fp-grandstaff](https://huggingface.co/PRAIG/smt-fp-grandstaff) (MIT) | ledger row and a width choice | needs an owner-run Linz job (post the exact command in the issue; the owner queues it) |
| #59 | Try Audiveris 5.9.0 on single tuning lines | `data/tools` Audiveris, 100 lines first | counts, and a ledger row if it works | CPU-only |

How to work: file or take the issue, branch `exp/<issue>-<name>`, pull request with "Closes #N" (README, "How we work"). Name any new scored model `hack.<issue>.<name>`.

## What a finished task hands in
A pull request that says "Closes #N" and adds: the result files (a small table or script output under `results/` or in `docs/`), the new score row copied from `data/eval/tuning_ledger.jsonl` if the task scores a model, and a filled "Verdict" in the issue (what you found, in one sentence with the numbers and n). The pull request is merged when the score is in the ledger and `python -m pytest -q tests` passes.

## Where to start, and who has what
- No cluster needed: #52 and #54 (CPU). Start with one of these if you have no GPU yet.
- One GPU, under two hours each: #50, #53, #56. After the Linz jobs end: #55 (CPU decode) and #51 (CPU, a long render).
- Take an issue by assigning yourself on its GitHub page; the assignee field is the list of who has what. Do not start an issue someone holds.

## Words used above
- **Line**: one picture of one system (one or two staves), with its true score written as text.
- **Tuning part, long third**: the 464 longest of the 1,396 tuning lines (longest by number of symbols in the true score).
- **Beam**: beam search; the decoder keeps several candidate outputs for a line instead of one.
- **`--recipe olimpic-synthetic-lmx:1`**: the training set `data/datasets/olimpic-synthetic-lmx`; the `:1` is its share (all of it).
- **Round A, B, C**: three planned sets of runs. A: five first runs that each change one thing, one random start each (done except one decode). B: combine what worked. C: three random starts of the B winner, then one look at the confirm part. Details: issue #42.
- **OMR-NED, kern, LMX**: see README and `docs/DATA.md`.

## What is in on 11-30, and what is not
In (measured, tuning part of OLiMPiC scanned, n = random starts):
- Round A: scan damage on all lines 0.2558 (n=1); damage with the paper's operations 0.2249 (n=1); 512k steps 0.2340 (n=1); height 384 void as run (the last 70,000 of 256,000 steps ran at height 256; guard added); 7B at height 512 only partly decoded (1,136 of 1,396 lines).
- The homr transformer retrained by us, epoch 6 of 35 planned: 0.2159 (n=1, all 1,396 lines). It uses the released staff and segmentation nets, so it is **not fully clean** and is never to be shown as the clean number. Next to it: homr 0.7.1 0.2016, homr main 0.1274 (saw our songs).
- The SMT damage row with n=3 (starts 1 and 2) only if the two 20-hour runs end in time: the cluster queue estimates their starts at 11-28 18:08Z and 19:00Z, so late evening 11-29 at best.
Not in:
- The fully clean homr number (retrained segmentation net, relation nets, full decode). The segmentation job is estimated to start 11-28 17:00Z, and the pair build (7 to 8 hours) and the relation nets follow it. It will not exist by 11-30.
- Epoch 12 of the homr transformer, unless its job (estimated start 11-28 12:59Z) ends in time.
- Any look at the confirm or sealed parts.
Estimates are from the cluster queue on 2026-11-27 19:10Z and may slip again.

## Nobody may touch
- The confirm and sealed test sets (`data/eval/*` tiers other than tuning): each is opened once, for a final model, by Ruggero's decision.
- `eval/harness.py` and the converters it lists: the scoring-code hash `47ede4e5f495926e` is stored with every result, and a change orphans them all.
- Data leaving the lab's shared dataset folder, and any upload to Hugging Face: only with Ruggero's word.
- Anything on the cluster that is not your own job: the account is shared; never cancel by user name.
