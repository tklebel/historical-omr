#!/bin/bash
# 1 H100 at MUSICA Linz: one 7B LoRA row (A3 / A3b of train/prereg/stage2_table.md), eager attention (D-2026-11-07-i: sdpa gives NaN gradients), then decode tuning-dev.
# usage: sbatch -J <name> --export=ALL,CELL=<run name>,MODEL=<hf id>,TARGET=kern|lmx jobs/musica/vlm_cell.slurm ; re-submit to resume (last.pt on /scratch); the submitter runs ops/gpu_gate.py 34 first (A07).
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 08:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/vlmcell.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh
cd $MUSICA_ROOT/historical-omr
source $MUSICA_ROOT/venvs/omr-vlm/bin/activate
export PYTHONUNBUFFERED=1 WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID OMR_ATTN=eager
dir=/scratch/fs201045/rl41113/omr-runs/$CELL; mkdir -p "$dir"
recipe=olimpic-synthetic-norm:1; [ "$TARGET" = lmx ] && recipe=olimpic-synthetic-lmx:1
grep -q "EXIT_CODE 0" "$dir/train.log" 2>/dev/null || { python train/train_vlm.py --model $MODEL --recipe $recipe --target $TARGET --lines 8000 --seed 0 --steps 2000 --flop-steps 0 --no-wandb --issue 34 --group stage2-vlm --out "$dir" >> "$dir/train.log" 2>&1; echo "EXIT_CODE $?" >> "$dir/train.log"; }
grep -q "EXIT_CODE 0" "$dir/train.log" || exit 1
grep -q "EXIT_CODE 0" "$dir/decode.log" 2>/dev/null || { python train/train_vlm.py decode "$dir" olimpic-scanned tuning >> "$dir/decode.log" 2>&1; echo "EXIT_CODE $?" >> "$dir/decode.log"; }
