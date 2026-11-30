#!/bin/bash
# usage: ops/run_timing.sh <gpu> <run> : greedy then beam 8 on the same 200 lines (every 7th of olimpic-scanned tuning), back to back on one card under its flock
cd /data/nfs/ruggsea/wt-beam-rerank
g=$1; run=$2; PY=/data/nfs/ruggsea/historical-omr/.venv-gpu/bin/python
rm -f train/runs/$run/pred/olimpic-scanned.tuning.nbest8*.subset.jsonl
CUDA_VISIBLE_DEVICES=$g flock /tmp/curve_watch_gpu$g.lock bash -c "NBEST_IDS=logs/ids_time200.txt NBEST_GREEDY=1 $PY ops/beam_nbest.py train/runs/$run olimpic-scanned tuning 8; NBEST_IDS=logs/ids_time200.txt $PY ops/beam_nbest.py train/runs/$run olimpic-scanned tuning 8" > logs/timing.$run.log 2>&1
echo EXIT_CODE $? >> logs/timing.$run.log
