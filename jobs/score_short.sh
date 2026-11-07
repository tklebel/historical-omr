#!/bin/bash
# On artemis: score the finished 2,000-step runs short.olimpic8k.<fmt>.s<seed> (issue #34, smallest training size) on OLiMPiC scanned tuning-dev. Re-runnable: skips scored runs and runs whose decode is not finished.
# usage: systemd-run --user --unit omr-score-short -p MemoryMax=32G -p MemorySwapMax=0 --working-directory=$PWD bash jobs/score_short.sh
cd /data/nfs/ruggsea/historical-omr
for fmt in kern kernlmx lmx; do for s in 0 1 2; do
  d=train/runs/short.olimpic8k.$fmt.s$s
  [ -d "$d" ] || continue
  [ -f "$d/score.olimpic-scanned.tuning.json" ] && continue
  grep -q "EXIT_CODE 0" "$d/decode.log" 2>/dev/null || continue
  .venv/bin/python -W ignore train/predict_smt.py score "$d" olimpic-scanned tuning short.olimpic8k.$fmt $s > "$d/score.log" 2>&1
  echo "$(date -u +%FT%TZ) $(basename "$d") EXIT_CODE $?" >> jobs/score_short.log
done; done
