#!/bin/bash
# Every 10 min run jobs/score_format2.sh (skips scored runs) until all 9 format2 runs have a score file or 08:00Z passes. Resumable: just start it again.
cd /data/nfs/ruggsea/historical-omr
while true; do
  bash jobs/score_format2.sh
  n=$(ls train/runs/format2.olimpic8k.*/score.olimpic-scanned.tuning.json 2>/dev/null | wc -l)
  [ "$n" -ge 9 ] && { echo "$(date -u +%FT%TZ) ALL 9 SCORED" >> jobs/score_format2.log; break; }
  [ "$(date -u +%H%M)" -ge 0800 ] && [ "$(date -u +%H%M)" -lt 1200 ] && { echo "$(date -u +%FT%TZ) stopped at 08:00Z with $n scored" >> jobs/score_format2.log; break; }
  sleep 600
done
