#!/bin/bash
# GPU job: one arm of the issue-138 GRPO pilot on one H100 (idle queue), then decode OLiMPiC scanned tuning with the frozen decoder.
# usage: sbatch jobs/musica/grpo_arm.slurm <arm A|B|C> <start run name in omr-runs> <seed> [tree]   (tree default: grpo-tree2 = branch exp/138-grpo-pilot2)
# sweep cells (DRIFT=0.15 relaxes the 5% held-out drift stop): TAG=cw1 LR=1e-5 WEIGHTS=bar_sum=0.1,tie_pitch=0.05 TEMP=1.2 (arm C only for WEIGHTS). Output folder grpo.${TAG:-arm}.<start>.s<seed>.
# arms: A continued supervised (train_smt, lr 1e-4, its own 16k lines), S supervised on the same fresh lines, lr and steps as B and C (grpo_smt.py --arm S), B/C GRPO. Env: FRESH=<sources>, STEPS, GPU_H.
# A: continued supervised train_smt from the start (steps = start + SUP_STEPS, same GPU time as B and C at SUP_STEPS/30000 h);  B, C: train/grpo_smt.py --max-gpu-hours $GPU_H.
# A preempted job is resubmitted with the same arguments: both trainers resume from last.pt of the arm's folder.
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 03:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/grpo.%j.log
arm=$1; base=$2; seed=$3; tree=${4:-grpo-tree2}
GPU_H=${GPU_H:-2.0}; SUP_STEPS=${SUP_STEPS:-60000}
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
RUNS=/scratch/fs201276/rl41113/omr-runs
cd /scratch/fs201276/rl41113/$tree
export PYTHONUNBUFFERED=1 PYTHONPATH=/data/fs201045/rl41113/historical-omr/overlay WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID
export OMR_SMT_HEIGHT=256
start=$RUNS/$base; out=$RUNS/grpo.${TAG:-$arm}.$base.s$seed
if [ "$arm" = A ]; then
  if [ ! -f $out/last.pt ]; then mkdir -p $out; cp $start/last.pt $start/manifest.json $out/; fi
  read recipe lines age target n <<< $(python3 -c "import json,sys;m=json.load(open(sys.argv[1]));print(m['recipe'],m['lines'],m.get('age','none'),m['target'],m['steps'])" $start/manifest.json)
  python train/train_smt.py --recipe $recipe --lines $lines --seed $(python3 -c "import json,sys;print(json.load(open(sys.argv[1]))['seed'])" $start/manifest.json) \
    --steps $((n + SUP_STEPS)) --age $age --target $target --no-wandb --issue 138 --out $out >> $out/train.log 2>&1; rc=$?
else
  mkdir -p $out
  python train/grpo_smt.py --init $start --arm $arm --seed $seed --steps ${STEPS:-3000} --max-gpu-hours $GPU_H ${FRESH:+--fresh $FRESH} ${LR:+--lr $LR} ${WEIGHTS:+--weights $WEIGHTS} ${TEMP:+--temperature $TEMP} ${DRIFT:+--max-drift $DRIFT} --out $out >> $out/train.log 2>&1; rc=$?
fi
echo "EXIT_CODE $rc" >> $out/train.log
[ $rc -eq 0 ] || exit $rc
[ -n "$NODECODE" ] && exit 0
python train/predict_smt.py decode $out olimpic-scanned tuning >> $out/decode.log 2>&1; echo "EXIT_CODE $?" >> $out/decode.log
