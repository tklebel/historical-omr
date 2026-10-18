#!/bin/bash
# On artemis: score the 9 stage1n runs copied back from Linz on tuning-dev (train/predict_smt.py score), one recipe per
# parallel lane, sizes in sequence. usage: systemd-run --user --unit omr-score-stage1n -p MemoryMax=48G -p MemorySwapMax=0 --working-directory=$PWD jobs/score_stage1n.sh
cd /data/nfs/ruggsea/historical-omr
for arm in grandstaff olimpic-syn mix; do
  (for n in 8000 4000 2000; do
     d=train/runs/stage1n-data-recipe.$arm.n$n
     [ -f "$d/score.olimpic-scanned.tuning.json" ] && continue
     .venv/bin/python -W ignore train/predict_smt.py score "$d" olimpic-scanned tuning "$(basename "$d")" 0 > "$d/score.log" 2>&1
     rc=$?
     echo "$(date -u +%FT%TZ) $(basename "$d") EXIT_CODE $rc" >> jobs/score_stage1n.log
   done) &
done
wait
echo "$(date -u +%FT%TZ) scorer end" >> jobs/score_stage1n.log
