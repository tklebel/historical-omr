# historical-omr

Optical music recognition (OMR): a program that reads a picture of printed sheet music and writes the score as a
computer file (MusicXML). This project aims at old, damaged scans, and trains its models without new human labels:
the training pictures are made by rendering existing digital scores and then making them look like old scans.
Goal, set on 2026-11-24: the best published result on old scans. Hackathon: 2026-11-30 to 2026-12-01.
homr is the best public open-source OMR program (a staff finder plus a transformer); it is the program to beat.
SMT is the Sheet Music Transformer, a small image-to-text model (10.9 million parameters) that we train from scratch.
"7B" is a 7-billion-parameter vision-language model that we fine-tune on the same lines.

## Start here (new colleague)

1. Read this file, then `docs/HACKATHON.md`: goal, starting model with its score and commands, seven tasks (GitHub issues labelled `hackathon`).
2. Look up what was already tried in `docs/EXPERIMENTS.md` (one row per experiment, with its issue) and what data exists in `docs/DATA.md`.
3. Take one issue, work on branch `exp/<issue>-<name>`, open a pull request ("How we work" below).

## Where it stands (2026-11-27)

No model of ours beats the best public comparison yet. Round A of the "beat homr" plan (five first training runs that each change one thing about the SMT:
damage style, steps, picture height) is scored, except S4 (a 7B model at picture height 512), whose decode is still running; more runs are queued on a cluster
(MUSICA, Linz site; plan in `train/prereg/beat_homr_roundA.json`). Live plan: `STATE.md` (top block). Every choice: `DECISIONS.md`.
Every accepted weakness: `LIMITATIONS.md`. Public progress page (one page, kept current):
https://claude.ai/artifact/NRZD5ycjMJrvM2CgXyeLEB

## Main numbers

Test: OLiMPiC scanned set, "tuning" part, 1,396 single piano lines (one line per picture). Score: OMR-NED, the
edit distance between predicted and true score, 0 is perfect, lower is better. Every score has n = number of
training runs behind it. The "tuning" part is for choosing models; a second part ("confirm", 1,076 lines) is looked at once
for a final model; a third part (a different set, sealed) is opened once at the end. All rows below are in `data/eval/tuning_ledger.jsonl` (not in git).

| model | OMR-NED | n | note |
|---|---|---|---|
| homr 0.7.1 (public program, as released) | 0.2016 | 1 | best fair comparison; confirm part: 0.2049 |
| homr main branch | 0.1274 | 1 | trained on our test songs: not a fair comparison |
| our 7B vision-language model | 0.2436 | 3 | |
| our small transformer (SMT) | 0.2548 | 3 | mean of three random starts |
| SMT, damage made like old scans (page list from paper), run `beat1.agepaper.s0` | 0.2249 | 1 | best of round A |
| SMT, 512,000 steps instead of 256,000 | 0.2340 | 1 | |
| homr transformer retrained by us, 6 of 35 planned epochs | 0.2159 | 1 | released staff and segmentation nets, so not fully clean yet |

"Clean homr" means: the image backbone is pretrained on ImageNet; every music-reading part is retrained on data
without our test works. The staff-finding nets are not yet retrained, and we have not checked whether the released
segmentation net saw our test songs. We do not claim to beat homr.

## Run the main things

Paths: the repo checkout on artemis is `/data/nfs/ruggsea/historical-omr`; its folder `data/` is a link to `/data/nfs/datasets/historical-omr`, so `data/models/...` in this file means `/data/nfs/datasets/historical-omr/models/...`.

Needs Linux, Python 3.12, and `uv` (install: https://docs.astral.sh/uv/). Decoding and training need an NVIDIA GPU
(CUDA 12 or newer, torch from `requirements.txt`); scoring and the tests run on CPU. There is no CPU-only training.
The data is not in git. It lives in the lab's shared dataset folder `/data/nfs/datasets/historical-omr` (unix group `cs2`; 18 GB of
training sets, the OLiMPiC test lists in `eval/olimpic-scanned/manifest.jsonl`, model files in `models/`), reachable on the lab machine artemis; in the repo checkout it appears as `data/`. A copy for cluster jobs is in `/data/fs201045/rl41113/historical-omr` (MUSICA, Linz). Members of `cs2` can read the folder; for the cluster ask Ruggero. A colleague outside `cs2` cannot yet rebuild the data from this repo alone.

Python is managed with `uv`. Setup on artemis (the lab machine): `cd /data/nfs/ruggsea/historical-omr && source .venv/bin/activate`.
From scratch: `uv venv --python 3.12 .venv && uv pip install -r requirements.txt`.
Check that the install works: `python -m pytest -q tests/test_height_guard.py` prints `5 passed`.

**1. Score a model on the OLiMPiC scanned set.** The model needs a run folder `RUN`, as written by training:
`last.pt` (the saved model) and `manifest.json` inside that folder (settings the run was trained with; example:
`data/models/linz_runs/beat1.age.s0/`). First write predictions (needs a GPU), then score (CPU, needs the data folder):
```
python train/predict_smt.py decode RUN olimpic-scanned tuning
python train/predict_smt.py score  RUN olimpic-scanned tuning MODEL_NAME 0
```
The last argument is the random-start number. To see a finished score without a GPU, on artemis:
`cat data/runs/beat1.age.s0/score.olimpic-scanned.tuning.json` (it shows `omr_ned` 0.2558, `n_pages` 1396). The score command prints one JSON line with `omr_ned`, a 95%
interval and `n_pages` (1,396 for this part), and appends one row to the ledger. Finished round A models with
their predictions and scores are in `data/runs/beat1.*.s0` and `data/models/linz_runs/`. The scoring code
`eval/harness.py` is frozen. Scoring-code hash `47ede4e5f495926e` (from `eval.harness.harness_hash()`, covering `eval/harness.py`,
`ir/score_ir.py` and the converters) is stored with every result, so never edit those files.

**2. Run one training job.** Real runs go to one H100 card on MUSICA through the free idle queue, one queue file per run:
```
sbatch -J NAME -t 24:00:00 jobs/musica/queue3.slurm jobs/musica/queue_beat1_h384c.txt
```
That file holds one line, the arguments of `train/train_smt.py`:
`NAME --recipe olimpic-synthetic-lmx:1 --target lmx --lines 8000 --seed 0 --issue 42 --group beat1 --no-wandb --steps 256000`
Meaning: `--recipe` names the training set (8,000 synthetic OLiMPiC lines, `data/datasets/olimpic-synthetic-lmx`),
`--target lmx` the output format (linearized MusicXML: the score as one line of tokens), `--lines` how many lines,
`--seed` the random start, `--issue` the GitHub issue that approves the run, `--group` a label, `--no-wandb` logs to files only,
`--steps` training steps (batch 16). Other options: `python train/train_smt.py --help`. One 256,000-step run took 19.8 H100-hours
(`data/models/linz_runs/beat1.age.s0/manifest.json`, field `gpu_hours`). Do not run it from nothing: ask Ruggero for cluster access and the
GPU rules first (see "Rules"). `train/AGENTS.md` and `jobs/musica/queue3.slurm` say how a run is stopped, resumed and decoded.

## How we work

Every experiment is a GitHub issue, filed from the template (`.github/ISSUE_TEMPLATE/experiment-issue.md`) before any run: question, test, what counts as a win, when to stop. Work on branch `exp/<issue number>-<short-name>`. The pull request adds the configs and the result files, says "Closes #N", and is merged when the score is in the ledger and the tests pass (template: `.github/pull_request_template.md`). After a merge, run `python ops/experiments_table.py`: it rebuilds `docs/EXPERIMENTS.md` and must report 0 scored models without an issue. Work done before this rule has issues written afterwards (label `backfilled`, first line says so); it was not run through a pull request. On this private personal repo every invited person can push to main, so the issue, branch and pull request path is a written convention that nothing enforces. The rule: issue, branch, pull request; nobody commits to main directly.

## File formats

`manifest.json` (written by training, one per run folder): `recipe` (training set, e.g. `olimpic-synthetic-lmx:1`), `target` (`lmx` or `kern`), `lines`, `seed` (random start), `steps`, `batch`, `lr`, `height` (picture height, 256 unless stated), `params`, `code_commit`, `gpu_hours`, `issue` (the GitHub issue that approved the run).
`data/eval/tuning_ledger.jsonl` (one JSON row per scored model, appended by the score command): `model`, `seed`, `eval_set` (`olimpic-scanned`), `omr_ned`, `n_pages` (lines scored), `harness_hash` (scoring-code hash), `gt_hash` (hash of the true answers), `scored_at`, `path` (the full score file).
`eval/harness.py`: the scoring code. It reads predicted MusicXML files and compares each with the true score.

## Access, licence, help

- Data and the cluster are not public. The shared dataset folder `/data/nfs/datasets/historical-omr` is open to the unix group `cs2` (lab machine artemis); the MUSICA cluster goes through Ruggero. There is no fixed procedure and no recorded waiting time.
- Without access you can still (1) run the tests, `python -m pytest -q tests`, and (2) score a fixed sample of 20 scanned lines with one model's predictions on a CPU: `python ops/score_sample.py samples/olimpic_scanned_20` prints `OMR-NED 0.1344 on 20 lines` in about 3 seconds (sample licence and source: `samples/olimpic_scanned_20/README.md`). Needs the environment from `requirements.txt`; no GPU, no data folder.
- Licence: the code is MIT (`LICENSE`). Data keeps the licences listed in `docs/DATA.md`. A model built on homr is AGPL-3.0 whatever the code licence.
- Who to ask: Ruggero first. Bugs and experiment ideas: a GitHub issue in this repo.

## Git history

On 2026-11-28 the commit messages of 56 of the 1,086 commits that record an experiment got the prefix `exp(#N): ` (N = the experiment issue); nothing else changed: same files, authors and dates, and `docs/commit_map.tsv` maps every old commit id to its new one. Commits that record a result without naming an issue or model keep their old subject. The history as it was before is kept under the tags `archive/before-standard-log-20261128-tip` (the exact old tip) and `archive/before-standard-log-20261128` (an earlier tip); run manifests and issue texts that name an old commit id stay valid through them. If you cloned before that date, clone again.

## Map

| folder | what is in it |
|---|---|
| `registry/` | one YAML row per data source (about 380 catalogues and sources) |
| `ingest/` | polite downloader: checks robots.txt, limits request rate, checks files, tracks disk use |
| `ir/` | one common score format, converters between formats, round-trip tests |
| `firewall/` | finds training data that overlaps the test data ("leaks") |
| `eval/` | frozen scoring code, test-set lists, rows for every comparison program |
| `synth/` and `train/degrade.py` | make fake scans from digital scores |
| `train/` | model training, decoding, queue code, `prereg/` (run plans written before the runs) |
| `ops/` | helper scripts: sizes, budget, run checks, crawl queues |
| `jobs/musica/` | cluster job scripts and queue files |
| `docs/` | plan (`docs/PLAN_v2.md`), reviews (`docs/reviews/`), notes per topic |
| `data/` | all bulk data and model files, never in git |
| `tracked_data_copy/` | frozen copy of small files that were tracked under `data/` before it became a link (2026-11-06): the OLiMPiC scan manifest, search lists, reports; nothing reads it; page-classifier labels moved out on 2026-11-27 (`tracked_data_copy/pagecls/README.md`) |

Words used in the repo: **canary** = a small known test file that must still convert correctly after any change to
the downloader. **Handoff** = notes passed between sessions (`handoff/`). **G1 to G12** = numbered checks in
`docs/PLAN_v2.md` (G1 download check, G2 storage budget, G3 canaries, G4 politeness, G5 format round trip, G6 leak
check, G9 frozen scoring, G11 claim table, G12 worker heartbeat; G7 calibration set, G8 hard-example selection, G10 pre-written decision rules).
`TUNING`, `CONFIRM` and `SEALED` are the three test tiers above. `WORKER_STATE_*.md` are scratch notes of helper agents; ignore them.

## Known limits

- 54,834 pages are converted from open sources (count in `SIZE.json`, with its date), but none of them is used in
  the models in the table: those train on 8,000 synthetic lines. Training on the converted pages has not started.
- 122 of the 8,000 synthetic training lines match an answer in our test sets (`L-2026-11-11-b`); homr main saw our
  test songs; the strong comparison program copista was probably trained on part of our test works (`L-2026-11-11-c`).
- Every score is n = 1 to 3 on one test set of piano lines. We have no number of our own on real full pages yet.

## Rules

- Never edit `eval/harness.py`. Never open the confirm or sealed test sets except for the final model.
- Cluster: free idle queue only; run `~/claude-code-config/bin/pick-lane.sh` first; no deleting anything at Linz without Ruggero's word.
- Downloads go through `ingest/` (robots.txt respected). No upload of data or models to Hugging Face.
- Do not commit weights, saved models, virtual environments or logs.

## Who to ask, licence

Ruggero (GitHub `ruggsea`) owns the project. Bug reports and experiment ideas: open a GitHub issue in this repo (experiments from the template, see "How we work"); for anything else tell Ruggero. There is no separate contribution guide. Each GPU run is recorded under a GitHub issue number (the `--issue` argument).
The progress page is a private page kept by the project session; if the link does not open, ask Ruggero. Licence: MIT for the code (`LICENSE`). Data sources keep their own licences; the SMB pages
(CC-BY-NC-4.0) stay out of released data, and the homr code (AGPL) is used only to run and retrain the comparison.
