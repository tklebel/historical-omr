#!/bin/bash
# On artemis: score the six format runs (issue #34) on tuning-dev, model format.olimpic8k.<kern|lmx> with seed label s<seed>.
# usage: systemd-run --user --unit omr-score-fmt -p MemoryMax=32G -p MemorySwapMax=0 --working-directory=$PWD jobs/score_format.sh
cd /data/nfs/ruggsea/historical-omr
for fmt in kern lmx; do for s in 0 1 2; do
  d=train/runs/format.olimpic8k.$fmt.s$s
  [ -f "$d/score.olimpic-scanned.tuning.json" ] && continue
  grep -q "EXIT_CODE 0" "$d/decode.log" 2>/dev/null || { echo "$(date -u +%FT%TZ) $d decode not finished" >> jobs/score_format.log; continue; }
  .venv/bin/python -W ignore train/predict_smt.py score "$d" olimpic-scanned tuning format.olimpic8k.$fmt $s > "$d/score.log" 2>&1
  echo "$(date -u +%FT%TZ) $(basename "$d") EXIT_CODE $?" >> jobs/score_format.log
done; done
