#!/bin/bash
# GPU job on GSC1: train one VLM row (A3 / A3b of train/prereg/stage2_table.md) with train/train_vlm.py, then decode tuning-dev.
# Re-submittable: train resumes from last.pt, a log that already ends in "EXIT_CODE 0" is skipped. Scoring runs on artemis afterwards.
# usage: sbatch [--time=..] jobs/gsc1/vlm_train.sbatch <run name> <train_vlm.py args without --out>
#   venv, once (light, a login node is fine; uv installs on /cl_tmp, no compile):
#     export UV_CACHE_DIR=/cl_tmp/lazzaron/uv-cache TMPDIR=/cl_tmp/lazzaron/tmp; uv venv --python 3.12 /cl_tmp/lazzaron/vlm-venv
#     uv pip install --python /cl_tmp/lazzaron/vlm-venv/bin/python --extra-index-url https://download.pytorch.org/whl/cu130 -r jobs/gsc1/vlm_requirements.txt
#   The submitter runs ops/gpu_gate.py <issue> <prereg json> on artemis first (A07, as hel_run.sh does); this job does not.
#SBATCH -p idealab_cs2 -A idealab_cs2 --gres=gpu:h200.140gb:1 -t 24:00:00 -J omr_vlm --cpus-per-task=16 --mem=200G
#SBATCH -o /cl_tmp/lazzaron/historical-omr/jobs/vlm.%j.log
source /cl_tmp/lazzaron/vlm-venv/bin/activate
cd /cl_tmp/lazzaron/historical-omr
export PYTHONUNBUFFERED=1 PYTHONPATH=$PWD/overlay HF_HOME=/cl_tmp/lazzaron/hf-cache WANDB_ENTITY=ruggero WANDB_PROJECT=historical-omr OMR_JOB=gsc1:$SLURM_JOB_ID
export CUDA_VISIBLE_DEVICES=${CUDA_VISIBLE_DEVICES:-0}
name=$1; shift
dir=train/runs/$name; mkdir -p "$dir"
grep -q "EXIT_CODE 0" "$dir/train.log" 2>/dev/null || { python train/train_vlm.py "$@" --out "$dir" >> "$dir/train.log" 2>&1; echo "EXIT_CODE $?" >> "$dir/train.log"; }
grep -q "EXIT_CODE 0" "$dir/train.log" || exit 1
grep -q "EXIT_CODE 0" "$dir/decode.log" 2>/dev/null || { python train/train_vlm.py decode "$dir" olimpic-scanned tuning >> "$dir/decode.log" 2>&1; echo "EXIT_CODE $?" >> "$dir/decode.log"; }
