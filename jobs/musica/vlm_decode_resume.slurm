#!/bin/bash
# 1 H100 at MUSICA Linz: RESUME a 7B decode that died (S4: OOM at batch 4 on a very wide height-512 line, 1,136 of 1,396 lines done). Lines already in pred/ are skipped; the rest run at --batch $B (default 1). Mixed batch sizes inside one decode are a limitation to state.
# usage: sbatch -J <name> --export=ALL,RUNDIR=<run dir>,B=1 jobs/musica/vlm_decode_resume.slurm
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 04:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/vlmresume.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh
cd $MUSICA_ROOT/historical-omr
source $MUSICA_ROOT/venvs/omr-vlm/bin/activate
export PYTHONUNBUFFERED=1 WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID OMR_ATTN=eager
export OMR_SMT_HEIGHT=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('height',256)))" "$RUNDIR/manifest.json")
python train/train_vlm.py decode "$RUNDIR" olimpic-scanned tuning --batch ${B:-1} >> "$RUNDIR/decode.log" 2>&1; rc=$?; echo "EXIT_CODE $rc (resume, batch ${B:-1})" >> "$RUNDIR/decode.log"
n=$(wc -l < "$RUNDIR/pred/olimpic-scanned.tuning.jsonl"); echo "predicted $n of 1396"; [ $rc = 0 ] && [ "$n" = 1396 ]
