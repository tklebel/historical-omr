#!/bin/bash
# Issue #170. usage: cell170.sh <run name> <start run> <seed> <arm C|T1|S> [extra grpo_smt args]; env STEPS (6000), then greedy decode of OLiMPiC tuning.
set -e
name=$1; start=$2; seed=$3; arm=$4; shift 4
cd /data/nfs/hussam/textdec/code170
export PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 WANDB_MODE=disabled OMR_JOB=$ERIS_JOB OMR_SMT_HEIGHT=256 HF_HOME=/data/nfs/hussam/huggingface TORCH_HOME=/data/nfs/hussam/torch
P=/data/nfs/hussam/envs/omr-textdec/bin/python; O=/data/nfs/hussam/textdec/runs/$name; mkdir -p $O
$P /data/nfs/hussam/textdec/run170.py grpo_smt --init /data/nfs/hussam/textdec/runs/$start --arm $arm --seed $seed --steps ${STEPS:-2000} --fresh olimpic-synthetic-lmx,rendered-128k-lmx \
  --issue 170 --keep-every ${KEEP:-500} --out $O "$@"
[ -n "$NODECODE" ] || $P train/predict_smt.py decode $O olimpic-scanned tuning
