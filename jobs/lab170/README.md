# Issue #170: RL aimed at tuplets, lab cluster scripts

Paths are the lab NFS paths of the runs (`/data/nfs/hussam/textdec`). The tree there is this branch, as `code170`.

- `cell170.sh`: one training run (`train/grpo_smt.py`), then the greedy decode of OLiMPiC scanned tuning.
- `run170.py`: runs `grpo_smt` or `tuprl_diag` with the leak-check fallback for `rendered-128k-lmx` (same as `jobs/lab155/run_train_smt.py`).
- `autoscore170.sh`: converts and scores each run when its decode is complete.

Code changes on this branch: `train/sample_decode.py` (`prefix`), `train/lmx_rewards.py` (`tuplet_f1`, rule `tuplet`),
`train/grpo_smt.py` (arm `T1`, `--force`, `--tuplet-share`, `--keep-every`, `group_advantages_forced`), `train/tuprl_diag.py` (step 0).
The tests of `tests/test_grpo.py` were not run on this branch (no pytest in the cluster env). A 3-step run of arm T1 was run.
