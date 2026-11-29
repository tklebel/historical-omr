#!/bin/bash
# 1 H100 at MUSICA Linz: 100-step smoke of train_vlm.py (LoRA, A3 Qwen2.5-VL-7B) with per-step log; finds which micro-batch / parameters give a NaN gradient (11-06/07 NaN, see LIMITATIONS).
# Needs venvs/omr-vlm and the model from jobs/musica/build_vlm_venv.slurm. The submitter runs ops/gpu_gate.py 34 first (A07).
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 01:30:00
#SBATCH -J omr-vlmsmoke -o /scratch/fs201276/rl41113/omr-runs/logs/vlmsmoke.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh
cd $MUSICA_ROOT/historical-omr
# 11-07: the CPU queue at Linz had 171 jobs pending (build job 183967 waited 12 h), so the venv and models are built here when missing (about 15 min of a GPU, accepted once)
[ -x $MUSICA_ROOT/venvs/omr-vlm/bin/python ] && [ -f $MUSICA_ROOT/venvs/omr-vlm/.built ] || { bash jobs/musica/build_vlm_venv.slurm && touch $MUSICA_ROOT/venvs/omr-vlm/.built; } || exit 1
source $MUSICA_ROOT/venvs/omr-vlm/bin/activate
export PYTHONUNBUFFERED=1 WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID
python train/train_vlm.py --model ${MODEL:-Qwen/Qwen2.5-VL-7B-Instruct} --recipe olimpic-synthetic-norm:1 --target kern --lines 8000 --seed 0 --steps 100 --flop-steps 0 \
  --log-every 1 --no-wandb --no-ckpt --issue 34 --group stage2-vlm-smoke --out train/runs/vlm.smoke100.${SLURM_JOB_ID}
