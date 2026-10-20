#!/bin/bash
# On artemis: score the 2 #30 runs (old code b34fce0, 8k olimpic-syn lines, seeds 1 and 2) as model
# stage1-data-recipe.olimpic-syn.n8000 on olimpic-scanned tuning (issue #30). Ends when both are scored.
# usage: systemd-run --user --unit omr-score-issue30 -p MemoryMax=32G -p MemorySwapMax=0 -E PATH="$PATH" -p WorkingDirectory=$PWD jobs/score_issue30.sh
cd /data/nfs/ruggsea/historical-omr
for s in 1 2; do
  d=train/runs/stage1-data-recipe.olimpic-syn.n8000.s$s
  [ -f "$d/score.olimpic-scanned.tuning.json" ] && continue
  grep -q "EXIT_CODE 0" "$d/decode.log" || { echo "$(date -u +%FT%TZ) $d decode not finished" >> jobs/score_issue30.log; continue; }
  .venv/bin/python -W ignore train/predict_smt.py score "$d" olimpic-scanned tuning stage1-data-recipe.olimpic-syn.n8000 $s > "$d/score.log" 2>&1
  echo "$(date -u +%FT%TZ) $(basename "$d") EXIT_CODE $?" >> jobs/score_issue30.log
done
echo "$(date -u +%FT%TZ) scorer end" >> jobs/score_issue30.log
