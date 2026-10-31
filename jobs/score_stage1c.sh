#!/bin/bash
# On artemis: score the six stage 1c runs (issue #33) on tuning-dev, model stage1c.pdmx.n8000.<age> with seed label s<seed>.
# usage: systemd-run --user --unit omr-score-1c -p MemoryMax=32G -p MemorySwapMax=0 --working-directory=$PWD jobs/score_stage1c.sh
cd /data/nfs/ruggsea/historical-omr
for age in page pagetext; do for s in 0 1 2; do
  d=train/runs/stage1c.pdmx.n8000.$age.s$s
  [ -f "$d/score.olimpic-scanned.tuning.json" ] && continue
  grep -q "EXIT_CODE 0" "$d/decode.log" || { echo "$(date -u +%FT%TZ) $d decode not finished" >> jobs/score_stage1c.log; continue; }
  .venv/bin/python -W ignore train/predict_smt.py score "$d" olimpic-scanned tuning stage1c.pdmx.n8000.$age $s > "$d/score.log" 2>&1
  echo "$(date -u +%FT%TZ) $(basename "$d") EXIT_CODE $?" >> jobs/score_stage1c.log
done; done
