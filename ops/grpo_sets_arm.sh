#!/bin/bash
# sets_arm.sh <arm> <base> <tree>: decode smb-dev2 and olimpic-drawn tuning with the arm's last.pt on artemis card 1 (under the curve-watch lock), then score
arm=$1; base=$2; tree=$3
d=/data/nfs/ruggsea/grpo_runs/grpo.$arm.$base.s0
cd $tree; source /data/nfs/ruggsea/historical-omr/.venv-gpu/bin/activate; export OMR_SMT_HEIGHT=256
for set in smb-dev2 olimpic-drawn; do
  flock /tmp/curve_watch_gpu1.lock env CUDA_VISIBLE_DEVICES=1 systemd-run --user --scope -q -p MemoryMax=20G python train/predict_smt.py decode $d $set tuning > $d.decode.$set.log 2>&1
  source /data/nfs/ruggsea/historical-omr/.venv/bin/activate
  systemd-run --user --scope -q -p MemoryMax=20G python train/predict_smt.py score $d $set tuning grpo.$arm.$base 0 > $d.score.$set.log 2>&1
  tail -1 $d.score.$set.log | cut -c1-250
  source /data/nfs/ruggsea/historical-omr/.venv-gpu/bin/activate
done
