# HANDOFF: historical-omr at 2026-11-30 08:00Z (hackathon start)

Written 2026-11-29 by the project session for whoever picks the work up. Read `README.md` first (what the project is, all scores); this file says what is running, where things are and what is open. Live plan: `STATE.md` top block. Every choice: `DECISIONS.md`. Every accepted weakness: `LIMITATIONS.md`.

## The one-paragraph state
Goal: the best published result on old scans. The bar is homr 0.7.1 at OMR-NED 0.2016 on the OLiMPiC scanned tuning part (1,396 lines, n=1; lower is better). A win needs the mean of 3 random starts at 0.1816 or lower (0.1816 = 0.2016 minus the margin 0.020; the three starts are `beat2.agerender.s0` from round B plus `beat3.agerender.s1` and `.s2` from round C) (docs/RECIPE.md, DECISIONS D-2026-11-29-aj). Nobody has won. Our best single start is 0.1967 (`beat2.agerender.s0`: our SMT, scan damage plus 8,000 rendered piano lines, n=1, no claim). Two more starts of that recipe are running on the cluster; their mean decides.

## What each number means (all on the tuning part, harness hash 47ede4e5f495926e)
- 0.2016 homr 0.7.1, n=1: the program to beat.
- 0.2566 SMT control (no damage), mean of 3 starts. 0.2344 SMT with scan damage, mean of 3 (SD 0.0083). 0.2043 same plus rendered lines, mean of 3 (runs 0.1967, 0.1998, 0.2164; SD 0.0106; not a win; 16,000 training lines against 8,000 in the damage-only runs, so not a clean ablation: docs/reviews/round_c_notes.md).
- homr transformer retrained by us (no test songs in its training): epoch 6 0.2159 (n=1, released staff nets); epoch 12 results in README table B (decode numbers there carry n and which nets).
- A score without its n is not a result. The confirm part (1,076 lines) and the sealed part are looked at once, for a final candidate only.

## Running or queued (cluster MUSICA, Linz site, free idle queue; `ssh musica-lnz`, then `source ~/musica-env.sh`)
| job id | what | state at hand-over |
|---|---|---|
| 235165 | `beat3.agerender.s1`, round C start 1 (issue #114) | started 11-29 18:09Z on one card each; expected end about 11-30 03:00Z including the decode (round B took 8.5 h); check `squeue -j 235165,235166` on Linz |
| 235166 | `beat3.agerender.s2`, round C start 2 | same (started 18:09Z too) |
Outputs: `/scratch/fs201276/rl41113/omr-runs/beat3.agerender.s1` and `.s2` (`last.pt`, `manifest.json`, `pred/`, `train.log`, `decode.log`; "EXIT_CODE 0" at the end of `decode.log` means finished). Then copy the model out with `md5sum`, score with `.venv/bin/python train/predict_smt.py score <run dir> olimpic-scanned tuning <model name> <seed as integer>` (model name `beat3.agerender`, seeds 1 and 2), memory-capped (`systemd-run --user --scope -p MemoryMax=24G`). Read the rule in DECISIONS D-2026-11-29-aj; before any win is stated, a cold audit by a sonnet agent on the three-start mean (Manager's order).
No further job without a task row and the Manager's word.

## Where things are
- Code: this repo. Train `train/train_smt.py`, decode `train/predict_smt.py`, scoring `eval/harness.py` (frozen: editing it orphans every scored result). Recipe: `docs/RECIPE.md`. Protocol: `docs/PROTOCOL.md`.
- Saved SMT models (with `manifest.json`): `/data/nfs/datasets/historical-omr/models/linz_runs/<run>/last.pt` (group cs2), including `beat2.agerender.s0` (md5 04e5de65...) and `beat1.h384d.s0`. Same files under `data/models/linz_runs/` in the owner's checkout. Commands to start from a model: `docs/HACKATHON.md`.
- Scores: `data/eval/tuning_ledger.jsonl` (not in git), one row per scored model; tables in README and `docs/EXPERIMENTS.md` are generated from it by `ops/experiments_table.py` plus `docs/main_numbers.tsv`.
- homr retrain: weights epoch 1-12 on Linz `/scratch/fs201276/rl41113/omr-runs/homr_clean_stage1/weights/`; epoch 12 copy on artemis `data/homr_clean/stage1_weights/epoch_12.pt` (md5 18b5ef9f12fcbe72286ffd0a671e1af8); decode scripts `data/homr_clean/stage1/`, decode packages `data/homr_clean/decode_pkg/`, clean nets `data/homr_clean/nets/out_segnet`, `out_relations`.
- Data: `docs/DATA.md`; rendered training lines `data/datasets/rendered-128k-lmx/` (156,290 lines; the `source` field in each line is empty, so per-source counts need the build report, row T147); scan library `data/scans/imslp-library/` (18,159 files, rights per file in `docs/reviews/imslp_library_fetch_1128.md`; imslp.org itself is not fetched, its robots.txt closes the scan routes).
- Linz space: fileset fs201045 is full; new job output goes to `/scratch/fs201276/rl41113/omr-runs`. `ops/sync_linz.sh <commit> jobs` copies the Slurm scripts (headers log to scratch). The 5 small files deleted on 11-29 are in `docs/DELETION_LOG.md`.

## Open (each is a task row with an owner in `supervisor/tasks/historical-omr.jsonl`; list with `python3 ~/workflow-oversight/next_rows.py historical-omr`)
- T186 round C (above). T35 M5: confirmation look and sealed test, only for a final candidate.
- T210 homr clean number: decodes done; read `docs/reviews/homr_clean_full_number.md` (verdict line) before quoting any homr-clean score.
- After the freeze (12-02): T189 bar-sum rescoring, T147 per-source counts, T143/T144/T149 speed and workflow code, T24 leak list v1b switch, T47 matcher, T188 staff-space run, T191 ACCOUNT.json, T114 ratio ablation, T213 protocol steps 4-6. Rows at [verify] wait for the Manager.
- Weights and runs on Linz that were erased as faulty under protocol 14: deletion needs Ruggero's word on an exact path list (not given).
- Open hackathon tasks: GitHub issues labelled `hackathon` (#50 to #56, #58, #59).

## Words
"The Manager" is the coordinating Claude session that talks to Ruggero (the project owner) and approves jobs. A "task row" (T186 and so on) is a line of the plan in `supervisor/tasks/historical-omr.jsonl`; `[verify]` means its check passes and the Manager has not yet confirmed it. "Round A, B, C" are the "beat homr" experiment rounds in `docs/reviews/beat_homr_plan_1124.md`. "Clean" for homr means no part of the model was trained on data containing our test songs. "7B" is the 7-billion-parameter vision-language model (README). GPU budget: 520 H100-hours in all, about 77 left after round C (Manager's figure, 11-29).

## Rules that bind you here
No Hugging Face upload. Databases read-only. GPUs 0-3 only on artemis. MUSICA only the idle queue, never a login node job. Commits as `ruggsea`, no AI or co-author lines, no weights or logs in git. Numbers go to Ruggero only by hand and through the Manager.

## Where each count on the data slides (4 to 6) comes from
Measured by our session on 2026-11-30, not audited. Re-run to check. Details: docs/reviews/opp_scores_1130.md.
- Lines in data/datasets/<set>/train.jsonl, `wc -l`: olimpic-synthetic-lmx 14,390; grandstaff 41,598; rendered-128k-lmx 156,290 (128,571 after the leak check, not reconciled, L-2026-11-11-a); pdmx-piano 80,002; the 23 `src-*` sets 224,859 together; smb-dev2-lmx 915; smb-ft-lmx 950.
- Scores with no scan, 253,619 with a file (floor): 254,035 `.mxl` files from `tar tzf data/raw/zenodo.org/15571083@r4/mxl.tar.gz | grep -c '\.mxl$'`, minus 416 scores of test-set works. data/pools/pdmx.jsonl has 253,661 rows (254,077 CSV rows minus 416), 41 of them without a score file. pdmx-piano: 80,002 lines in the folder; SIZE.json counts 75,136 as usable after the whole leak chain; the difference is not reconciled line by line.
- Old scans: 332,788 rows in data/pools/scans.jsonl, 330,536 distinct image hashes (about 330,500 distinct scans); listed, not all downloaded; that none has a digital score is not checked. Paper patches 449 from 141 pages: data/paper_bg.
- Test and sealed pages, `wc -l` of data/eval/<set>/manifest.jsonl: olimpic-scanned 2,472 (1,396 tuning + 1,076 confirm); Lieder 64; Quartets 252; Polish 112; MusiCorpus 309; CollabScore 172.
