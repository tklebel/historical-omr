#!/bin/bash
# GPU job on GSC1: decode the confirm tier for ONE finished run (decoding is unlimited; only scoring is the single look).
# Mirror of jobs/musica/decode_confirm.slurm. Tree: /cl_tmp/lazzaron/historical-omr (code, overlay, images, run dir).
# usage: sbatch jobs/gsc1/decode_confirm.sbatch <run name>
#SBATCH -p idealab_cs2 -A idealab_cs2 --gres=gpu:h200.140gb:1 -t 01:00:00 -J omr_decode_confirm
#SBATCH -o /cl_tmp/lazzaron/historical-omr/jobs/decode_confirm.%j.log
source /cl_tmp/lazzaron/vllm-venv/bin/activate
cd /cl_tmp/lazzaron/historical-omr
export PYTHONUNBUFFERED=1 PYTHONPATH=$PWD/overlay WANDB_MODE=disabled
dir=train/runs/$1
python train/predict_smt.py decode "$dir" olimpic-scanned confirm >> "$dir/decode_confirm.log" 2>&1; rc=$?
echo "EXIT_CODE $rc" >> "$dir/decode_confirm.log"; exit $rc
