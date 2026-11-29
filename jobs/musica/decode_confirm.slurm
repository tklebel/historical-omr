#!/bin/bash
# GPU job: decode the confirm tier for ONE finished run (decoding is unlimited; only scoring is the single look).
# usage: sbatch jobs/musica/decode_confirm.slurm <run name>
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 01:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/decode_confirm.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
cd /data/fs201045/rl41113/historical-omr
export PYTHONUNBUFFERED=1 PYTHONPATH=$PWD/overlay WANDB_MODE=disabled
dir=train/runs/$1
MANIFEST=$dir/manifest.json
export OMR_SMT_HEIGHT=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('height',256)))" "$MANIFEST")   # decode height = the manifest height (D-2026-11-24-ah; the guard refuses otherwise)
python train/predict_smt.py decode "$dir" olimpic-scanned confirm >> "$dir/decode_confirm.log" 2>&1; rc=$?
echo "EXIT_CODE $rc" >> "$dir/decode_confirm.log"; exit $rc
