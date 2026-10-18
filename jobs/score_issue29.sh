#!/bin/bash
# On artemis: score the 3 #29 runs (as-converted OLiMPiC targets, today's code, seeds 0-2 at 8k lines) as each finishes
# decoding on hel, as model stage1n-asconv.olimpic-syn.n8000 with seed label 0/1/2 (issue #29).
# Ends when all 3 are scored, or at 06:00Z (hel night window over; a failed run is reported, not retried here).
# usage: systemd-run --user --unit omr-score-issue29 -p MemoryMax=32G -p MemorySwapMax=0 --working-directory=$PWD jobs/score_issue29.sh
cd /data/nfs/ruggsea/historical-omr
while :; do
  left=0
  for s in 0 1 2; do
    d=train/runs/stage1n-asconv.olimpic-syn.n8000; [ $s -gt 0 ] && d=$d.s$s
    [ -f "$d/score.olimpic-scanned.tuning.json" ] && continue
    left=$((left+1))
    grep -q "EXIT_CODE 0" "$d/decode.log" 2>/dev/null || continue
    .venv/bin/python -W ignore train/predict_smt.py score "$d" olimpic-scanned tuning stage1n-asconv.olimpic-syn.n8000 $s > "$d/score.log" 2>&1
    rc=$?
    echo "$(date -u +%FT%TZ) $(basename "$d") EXIT_CODE $rc" >> jobs/score_issue29.log
  done
  [ $left -eq 0 ] && break
  [ "$(date -u +%H%M)" -ge 0600 ] && [ "$(date -u +%H%M)" -lt 1200 ] && { echo "$(date -u +%FT%TZ) stopped at 06:00Z with $left unscored" >> jobs/score_issue29.log; break; }
  sleep 120
done
echo "$(date -u +%FT%TZ) scorer end" >> jobs/score_issue29.log
