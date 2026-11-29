#!/bin/bash
# 1 H100 at MUSICA Linz: fresh decode of tuning-dev for a finished 7B cell at the logged batch 4 (Manager 2026-11-09: seeds 1 and 2 rest on logged settings). Writes <cell>.bs4 with symlinks to the checkpoint; the original run dir is untouched.
# usage: sbatch -J <name> --export=ALL,CELL=<run name> jobs/musica/vlm_decode_bs4.slurm
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 04:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/vlmbs4.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh
cd $MUSICA_ROOT/historical-omr
source $MUSICA_ROOT/venvs/omr-vlm/bin/activate
export PYTHONUNBUFFERED=1 WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID OMR_ATTN=eager
src=/scratch/fs201045/rl41113/omr-runs/$CELL; dir=$src.bs4; mkdir -p "$dir"
for f in last.pt manifest.json; do ln -sf "$src/$f" "$dir/$f"; done
MANIFEST=$dir/manifest.json
export OMR_SMT_HEIGHT=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('height',256)))" "$MANIFEST")   # decode height = the manifest height (D-2026-11-24-ah; the guard refuses otherwise)
python train/train_vlm.py decode "$dir" olimpic-scanned tuning --batch 4 >> "$dir/decode.log" 2>&1; rc=$?; echo "EXIT_CODE $rc (batch 4, fresh decode)" >> "$dir/decode.log"
n=$(wc -l < "$dir/pred/olimpic-scanned.tuning.jsonl"); echo "$CELL predicted $n of 1396 at batch 4"; [ $rc = 0 ] && [ "$n" = 1396 ]
