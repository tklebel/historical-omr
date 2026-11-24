#!/bin/bash
# S4 of the plan to beat homr (issue #42): Qwen2.5-VL-7B LoRA, LMX, 2,000 steps, start 0, lines at height 512 (OMR_SMT_HEIGHT=512; the 7B imports the same loader as SMT). Same flags as vlm_cell_seed.slurm; micro-batch 2 (image tokens are about 4 times the 256 run: 1,260 per tuning line at 512 against 315).
# usage: sbatch -J beat1-vlm512 jobs/musica/vlm_s4.slurm ; the submitter runs ops/gpu_gate.py 42 train/prereg/beat_homr_roundA.json first (A07).
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 24:00:00
#SBATCH -o /data/fs201045/rl41113/historical-omr/jobs/musica/vlmcell.%j.log
source ~/musica-env.sh
cd $MUSICA_ROOT/historical-omr
source $MUSICA_ROOT/venvs/omr-vlm/bin/activate
export PYTHONUNBUFFERED=1 WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID OMR_ATTN=eager OMR_SMT_HEIGHT=512
dir=/scratch/fs201045/rl41113/omr-runs/beat1.vlm512.s0; mkdir -p "$dir"
MODEL=Qwen/Qwen2.5-VL-7B-Instruct
grep -q "EXIT_CODE 0" "$dir/train.log" 2>/dev/null || { python train/train_vlm.py --model $MODEL --recipe olimpic-synthetic-lmx:1 --target lmx --lines 8000 --seed 0 --steps 2000 --flop-steps 0 --micro-batch 2 --no-wandb --issue 42 --group beat1 --out "$dir" >> "$dir/train.log" 2>&1; echo "EXIT_CODE $?" >> "$dir/train.log"; }
grep -q "EXIT_CODE 0" "$dir/train.log" || exit 1
grep -q "EXIT_CODE 0" "$dir/decode.log" 2>/dev/null || { python train/train_vlm.py decode "$dir" olimpic-scanned tuning --batch 4 >> "$dir/decode.log" 2>&1; echo "EXIT_CODE $?" >> "$dir/decode.log"; }
