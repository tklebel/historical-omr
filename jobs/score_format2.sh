#!/bin/bash
# On artemis: score every finished format2.* run (stage 2 format table rerun on corrected targets, issue #34) on OLiMPiC scanned tuning-dev. Re-runnable: skips scored runs and runs whose decode is not finished.
# usage: systemd-run --user --unit omr-score-f2 -p MemoryMax=32G -p MemorySwapMax=0 --working-directory=$PWD bash jobs/score_format2.sh
cd /data/nfs/ruggsea/historical-omr
for fmt in kern both kernlmx lmx; do for s in 0 1 2 3 4; do
  d=train/runs/format2.olimpic8k.$fmt.s$s
  [ -d "$d" ] || continue
  [ -f "$d/score.olimpic-scanned.tuning.json" ] && continue
  grep -q "EXIT_CODE 0" "$d/decode.log" 2>/dev/null || continue
  .venv/bin/python -W ignore train/predict_smt.py score "$d" olimpic-scanned tuning format2.olimpic8k.$fmt $s > "$d/score.log" 2>&1
  echo "$(date -u +%FT%TZ) $(basename "$d") EXIT_CODE $?" >> jobs/score_format2.log
done; done
