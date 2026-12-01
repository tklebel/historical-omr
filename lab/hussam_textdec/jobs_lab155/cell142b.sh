#!/bin/bash
# Issue #142 picture run, variant launcher (cell142.sh is left untouched for the running jobs).
# usage: cell142b.sh <run name> <seed> <arm 1|2|3> <small|big> [init decoder .pt]
# env: CODE (repo copy, default code142), LINES (override the line count of arms 1 and 3), KEEP (--keep-every N), EXTRA (extra train_smt flags)
# Common (#142): MuSViT at 2e-5, decoder 1e-4, LMX-plus, --age olimpic, 40,000 steps, batch 16, height 256. Then greedy decode of the tuning lines.
set -e
name=$1; seed=$2; arm=$3; size=$4; init=$5
B="olimpic-synthetic-lmxplus:8219"; A="rendered-plus-verovio-lmx:64090,rendered-plus-musescore-lmx:64440"
case $arm in 2) rec="$B,$A"; n=136749;; 1|3) rec="olimpic-synthetic-lmxplus:1"; n=${LINES:-8219};; esac
[ "$arm" = 1 ] && [ -z "$init" ] && { echo "arm 1 needs an init decoder"; exit 2; }
dims=""; [ "$size" = big ] && dims="--d-model 512 --dim-ff 2048"
cd ${CODE:-/data/nfs/hussam/textdec/code142}
export PYTHONUNBUFFERED=1 WANDB_MODE=disabled OMR_JOB=$ERIS_JOB OMR_SMT_HEIGHT=256
P=/data/nfs/hussam/envs/omr-textdec/bin/python; O=/data/nfs/hussam/textdec/runs/$name; mkdir -p $O
$P /data/nfs/hussam/textdec/run_train_smt.py --recipe $rec --target lmxplus --lines $n --seed $seed --issue 142 --group pretrain --no-wandb \
  --steps 40000 --batch 16 --lr 1e-4 --age olimpic --age-share 1.0 --encoder musvit --encoder-lr 2e-5 $dims ${KEEP:+--keep-every $KEEP} $EXTRA ${init:+--init-decoder $init} --out $O
$P train/predict_smt.py decode $O olimpic-scanned tuning
