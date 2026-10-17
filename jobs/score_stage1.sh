#!/bin/bash
# On artemis: score each stage-1 run on tuning-dev as soon as its decode has finished (train/predict_smt.py score).
# Ends when both hel queues have logged "queue end" (one card runs two chained queues) and every decoded run is scored.
# usage: systemd-run --user --unit omr-score-stage1 -p MemoryMax=48G -p MemorySwapMax=0 --working-directory=$PWD jobs/score_stage1.sh
cd /data/nfs/ruggsea/historical-omr
while :; do
  for d in train/runs/stage1-data-recipe.*; do
    [ -f "$d/score.olimpic-scanned.tuning.json" ] && continue
    grep -q "EXIT_CODE 0" "$d/decode.log" 2>/dev/null || continue
    .venv/bin/python -W ignore train/predict_smt.py score "$d" olimpic-scanned tuning "$(basename "$d")" 0 > "$d/score.log" 2>&1
    rc=$?   # before any $(...) expansion, which resets $?
    echo "$(date -u +%FT%TZ) $(basename "$d") EXIT_CODE $rc" >> jobs/score_stage1.log
  done
  [ "$(grep -c "queue end" jobs/hel_queue.1.log 2>/dev/null)" -ge 2 ] && [ -z "$(for d in train/runs/stage1-data-recipe.*; do grep -q "EXIT_CODE 0" $d/decode.log 2>/dev/null && [ ! -f $d/score.olimpic-scanned.tuning.json ] && echo x; done)" ] && break
  sleep 120
done
echo "$(date -u +%FT%TZ) scorer end" >> jobs/score_stage1.log
