#!/bin/bash
# score_arm.sh <arm> <base> <tree wt dir>: pull the run's pred and manifest from Linz, score OLiMPiC tuning with the frozen scorer (manifest-based predict_smt.score)
arm=$1; base=$2; tree=$3
d=/data/nfs/ruggsea/grpo_runs/grpo.$arm.$base.s0
mkdir -p $d; rsync -a --exclude last.pt musica-lnz:/scratch/fs201276/rl41113/omr-runs/grpo.$arm.$base.s0/ $d/
cd $tree; source /data/nfs/ruggsea/historical-omr/.venv/bin/activate; export OMR_SMT_HEIGHT=256
systemd-run --user --scope -q -p MemoryMax=20G python train/predict_smt.py score $d olimpic-scanned tuning grpo.$arm.$base 0 > $d.score.log 2>&1
tail -1 $d.score.log | cut -c1-260
