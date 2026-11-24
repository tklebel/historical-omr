#!/bin/bash
cd /data/nfs/ruggsea/historical-omr
export OMP_NUM_THREADS=4
for pair in matched:smt.matched.lmx.256k.tupfix3 bs4:vlm.a3.lmx.bs4.tupfix3; do src=${pair%%:*}; model=${pair#*:}; for s in 0 1 2; do
  d=data/runs/tupfix3/$src.s$s
  [ -f $d/score.olimpic-scanned.tuning.json ] && continue
  taskset -c 284-299 .venv/bin/python -W ignore train/predict_smt.py score $d olimpic-scanned tuning $model $s > $d/score.stdout 2>&1
  echo "$(date -u +%FT%TZ) $src.s$s EXIT $?"
done; done
