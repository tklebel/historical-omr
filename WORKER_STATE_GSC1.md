# WORKER_STATE_GSC1
Tasks: 1 file set+size, 2 rsync, 3 venv, 4 models. Status: started.
## Task 1 (file set) - DONE
Training/decoding opens: train/*.py (+vocab_*.json), data/raw/git/smt (imports smt_model, data_augmentation), data/datasets/olimpic-synthetic-{norm,lmx}/train.jsonl, leak_check.json + work_exclusion.json of olimpic-synthetic and -norm (lmx uses removesuffix -> olimpic-synthetic), images: 16,862 PNG = 14,390 train lines (norm and lmx share the same images) + 2,472 scanned eval (tuning 1396 + confirm 1076), eval manifest data/eval/olimpic-scanned/manifest.jsonl. Not needed on GSC1: eval/ , firewall/, ops/ (scoring runs on artemis; sbatch does not call gpu_gate).
Sizes measured: images 1.425 GB total (python sum of getsize); jsonl 60 MB; smt repo 1.4 MB. Total ~1.5 GB (<40 GB).
Path override: jsonl image paths are absolute /data/nfs/...; GSC1 has no /data/nfs and no root -> jobs/gsc1/sync_to_gsc1.sh rewrites the prefix to /cl_tmp/lazzaron/historical-omr/ in the GSC1 copies of the 3 jsonl (as the earlier manifest copy there already did). No env var needed.
## Task 2 - running (sync_to_gsc1.sh)
Task 2 DONE: sync_to_gsc1.sh printed SYNC_DONE. md5 of 50 random PNGs artemis vs GSC1: "MD5_ALL_MATCH 50". Remote check: 31,252 jsonl rows (14390+14390+2472), missing images 0; image paths now /cl_tmp/lazzaron/historical-omr/... (prefix rewritten in the GSC1 copies of the 3 jsonl). train/ code, data/raw/git/smt, jobs/gsc1 copied. NOTE: the GSC1 tree has no .git so manifest code_commit will be empty.
Task 3/4: jobs submitted: build_vlm_venv.sbatch -> (afterok) download_vlm_models.sbatch and verify_vlm_venv.sbatch (ids below).
## Status at stop (~1 h after submit)
Jobs on GSC1 still PENDING (Priority): 5760933 build venv (CPU, idealab_cs2) -> afterok: 5760934 download both models, 5760935 verify GPU (<=10 min). Nothing ran yet, so tasks 3 and 4 are UNVERIFIED.
To resume: ssh gsc1 'squeue -j 5760933,5760934,5760935; tail /cl_tmp/lazzaron/historical-omr/jobs/vlm_venv.5760933.log'. Check vlm_dl.5760934.log for "REPO ... revision ..." lines and DL_OK, vlm_verify.5760935.log for VERIFY_OK.
Known risks: (a) vlm_train.sbatch sets PYTHONPATH=$PWD/overlay (old scipy 1.16/skimage/tifffile shadowing venv versions); verify job uses the same PYTHONPATH, so a failure there points at it -> drop PYTHONPATH from vlm_train.sbatch. (b) uv index strategy set to unsafe-best-match for torch+cu130.
