#!/bin/bash
# On artemis: score the 4 stage1n seed runs (seeds 1, 2 at 8k lines for mix and olimpic-syn) as each finishes on hel,
# as model stage1n-data-recipe-seeds.<recipe>.n8000 with seed label s<seed> (train/prereg/stage1n-data-recipe.json).
# Ends when all 4 are scored, or at 06:00Z (hel night window over; a failed run is reported, not retried here).
# usage: systemd-run --user --unit omr-score-seeds -p MemoryMax=32G -p MemorySwapMax=0 --working-directory=$PWD jobs/score_stage1n_seeds.sh
cd /data/nfs/ruggsea/historical-omr
while :; do
  left=0
  for arm in mix olimpic-syn; do for s in 1 2; do
    d=train/runs/stage1n-data-recipe-seeds.$arm.n8000.s$s
    [ -f "$d/score.olimpic-scanned.tuning.json" ] && continue
    left=$((left+1))
    grep -q "EXIT_CODE 0" "$d/decode.log" 2>/dev/null || continue
    .venv/bin/python -W ignore train/predict_smt.py score "$d" olimpic-scanned tuning stage1n-data-recipe-seeds.$arm.n8000 $s > "$d/score.log" 2>&1
    rc=$?
    echo "$(date -u +%FT%TZ) $(basename "$d") EXIT_CODE $rc" >> jobs/score_stage1n_seeds.log
  done; done
  [ $left -eq 0 ] && break
  [ "$(date -u +%H%M)" -ge 0600 ] && [ "$(date -u +%H%M)" -lt 1200 ] && { echo "$(date -u +%FT%TZ) stopped at 06:00Z with $left unscored" >> jobs/score_stage1n_seeds.log; break; }
  sleep 120
done
echo "$(date -u +%FT%TZ) scorer end" >> jobs/score_stage1n_seeds.log
