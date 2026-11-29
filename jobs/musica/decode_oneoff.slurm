#!/bin/bash
# One decode of a run directory at an explicit height (diagnostic): usage: sbatch --export=ALL,RUNDIR=<dir>,H=<height> jobs/musica/decode_oneoff.slurm
# The run directory must hold last.pt and a manifest whose height equals H (for a diagnostic copy, edit the copy's manifest, never the original).
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 01:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/decode_oneoff.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
cd /data/fs201045/rl41113/historical-omr
export PYTHONUNBUFFERED=1 PYTHONPATH=$PWD/overlay WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID OMR_SMT_HEIGHT=$H
python train/predict_smt.py decode "$RUNDIR" olimpic-scanned tuning > "$RUNDIR/decode.log" 2>&1; echo "EXIT_CODE $?" >> "$RUNDIR/decode.log"
tail -2 "$RUNDIR/decode.log" | cut -c1-200
