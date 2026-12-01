#!/bin/bash
# RL stage on a kept checkpoint of a hero run (issue #138, morning kit section 1). One H100, idle queue, then greedy decode of OLiMPiC scanned tuning.
# usage: sbatch -t 04:00:00 --export=ALL jobs/musica/grpo_stage.slurm <run in omr-runs> <weights file, e.g. step_288000.pt> <steps> <seed>
#   output folder (a train_smt-style run: last.pt + manifest.json, ready for train/predict_smt.py decode/score):
#   /scratch/fs201276/rl41113/omr-runs/<run>.<weights stem>.grpo.s<seed>
# Settings (tonight's sweep chose them; env overrides): LR, WEIGHTS (rule penalties, arm C), TEMP, GPU_H (stop after this many GPU-hours).
# Training lines: the hero run uses every line of its recipe sources (checked: no unseen line is left), so by default the RL stage trains on its own lines (about 13 epochs seen at 112k steps, so not memorised);
# FRESH=1 asks for unseen lines of the same sources (--fresh), which only works for a start that did not take them all.
# A preempted job is resubmitted with the same arguments: grpo_smt resumes from the folder's last.pt.
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 04:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/grpostage.%j.log
run=$1; ckpt=$2; steps=$3; seed=$4
LR=${LR:-1e-5}; GPU_H=${GPU_H:-3.0}
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
RUNS=/scratch/fs201276/rl41113/omr-runs
cd /scratch/fs201276/rl41113/${TREE:-grpo-tree2}
export PYTHONUNBUFFERED=1 PYTHONPATH=/data/fs201045/rl41113/historical-omr/overlay WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID OMR_SMT_HEIGHT=256
out=$RUNS/$run.${ckpt%.pt}.grpo.s$seed; mkdir -p $out
fresh=$(python3 -c "import json,sys;print(','.join(p.split(':')[0] for p in json.load(open(sys.argv[1]))['recipe'].split(',')))" $RUNS/$run/manifest.json)
FRESHARG=""; [ -n "$FRESH" ] && FRESHARG="--fresh $fresh"
python train/grpo_smt.py --init $RUNS/$run --init-ckpt $ckpt --arm C --seed $seed --steps $steps --max-gpu-hours $GPU_H --lr $LR \
  ${FRESHARG} ${WEIGHTS:+--weights $WEIGHTS} ${TEMP:+--temperature $TEMP} --out $out >> $out/train.log 2>&1; rc=$?
echo "EXIT_CODE $rc" >> $out/train.log
[ $rc -eq 0 ] || exit $rc
[ -n "$NODECODE" ] && exit 0
python train/predict_smt.py decode $out olimpic-scanned tuning >> $out/decode.log 2>&1; echo "EXIT_CODE $?" >> $out/decode.log
