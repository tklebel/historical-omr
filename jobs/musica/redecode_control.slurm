#!/bin/bash
# Re-decode the three SMT 256k control checkpoints (matched.s0..s2) with the current decoder path (fp32 KV cache), same lines, same height 256.
# The old control scores were decoded with the bf16 path of 2026-11-10 (about 0.003 different, LIMITATIONS L-2026-11-27-d). usage: sbatch jobs/musica/redecode_control.slurm
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 02:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/redecode_control.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
cd /data/fs201045/rl41113/historical-omr
export PYTHONUNBUFFERED=1 PYTHONPATH=$PWD/overlay WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID OMR_SMT_HEIGHT=256
for s in 0 1 2; do
  d=/scratch/fs201276/rl41113/omr-runs/redecode.matched.s$s
  grep -q "EXIT_CODE 0" $d/decode.log 2>/dev/null || { python train/predict_smt.py decode $d olimpic-scanned tuning > $d/decode.log 2>&1; echo "EXIT_CODE $?" >> $d/decode.log; }
  tail -1 $d/decode.log
done
