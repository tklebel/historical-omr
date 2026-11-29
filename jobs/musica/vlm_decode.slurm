#!/bin/bash
# 1 H100 at MUSICA Linz: decode-only rerun for a 7B cell whose decode ran out of memory at batch 16 (624 of 1,396 lines, 11-08 audit). Resumes from the lines already predicted; batch 4.
# usage: sbatch -J <name> --export=ALL,CELL=<run name> jobs/musica/vlm_decode.slurm
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 04:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/vlmdec.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh
cd $MUSICA_ROOT/historical-omr
source $MUSICA_ROOT/venvs/omr-vlm/bin/activate
export PYTHONUNBUFFERED=1 WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID OMR_ATTN=eager
dir=/scratch/fs201045/rl41113/omr-runs/$CELL
export OMR_SMT_HEIGHT=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('height',256)))" "$dir/manifest.json")   # decode height = the manifest height (D-2026-11-24-ah)
python train/train_vlm.py decode "$dir" olimpic-scanned tuning --batch 4 >> "$dir/decode.log" 2>&1; rc=$?; echo "EXIT_CODE $rc (batch 4 rerun)" >> "$dir/decode.log"
n=$(wc -l < "$dir/pred/olimpic-scanned.tuning.jsonl"); echo "$CELL predicted $n of 1396"; [ $rc = 0 ] && [ "$n" = 1396 ]
