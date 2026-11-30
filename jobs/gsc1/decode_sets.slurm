#!/bin/bash
# GPU job on the GSC1 hydra node (8x H200, Uni Graz): decode eval sets with a finished run, 1 GPU. Same steps as the decode half of
# jobs/musica/queue3.slurm. The partition idealab can be suspended by the other group; a suspended job resumes by itself, and a
# decode restarted from scratch (pred/*.jsonl is resumable, rows already written are kept) loses at most one batch of 48 lines.
# usage: sbatch jobs/gsc1/decode_sets.slurm <run name under $ROOT/runs> <set1,set2,...>      (tier is always tuning)
# tree on GSC1: /cl_tmp/lazzaron/omr-decode/{code,.venv}; the run folder is code/runs/<run> (manifest.json + last.pt);
# eval manifests there have image paths rewritten to code/data/img/<set>/<page_id>.png (tuning rows only).
# After the job: pull <run>/pred/<set>.tuning.jsonl back and score on a CPU host (train/predict_smt.py score).
#SBATCH -A idealab -p idealab --gres=gpu:h200.140gb:1 --cpus-per-task=8 --mem=48G -t 01:00:00
#SBATCH -J omr-decode
#SBATCH -o /cl_tmp/lazzaron/omr-decode/logs/decode.%j.log
BASE=/cl_tmp/lazzaron/omr-decode
ROOT=$BASE/code
RUN=$1; SETS=${2//,/ }
[ -z "$RUN" ] || [ -z "$SETS" ] && { echo "usage: sbatch decode_sets.slurm <run> <set1,set2>"; exit 2; }
dir=$ROOT/runs/$RUN
[ -f "$dir/last.pt" ] && [ -f "$dir/manifest.json" ] || { echo "no last.pt + manifest.json in $dir"; exit 2; }
source $BASE/.venv/bin/activate
cd $ROOT
export PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 WANDB_MODE=disabled HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 OMR_JOB=gsc1-$SLURM_JOB_ID
export OMR_SMT_HEIGHT=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('height',256)))" "$dir/manifest.json")   # decode height = manifest height (the guard refuses a mismatch)
nvidia-smi -L | head -1
for set in $SETS; do
  log=$dir/decode.log   # EXIT_CODE lines as in queue3.slurm; score() refuses unless the last one is 0
  python train/predict_smt.py decode "$dir" "$set" tuning >> "$log" 2>&1; rc=$?
  echo "EXIT_CODE $rc" >> "$log"
  echo "$(date -u +%FT%TZ) $RUN $set EXIT_CODE $rc rows $(wc -l < $dir/pred/$set.tuning.jsonl 2>/dev/null)"
  [ $rc -ne 0 ] && exit $rc   # stop at the first failure, as queue3.slurm does
done
