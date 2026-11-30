#!/bin/bash
# usage: ops/run_nbest.sh <gpu> <run> <eval_set> [beam]; one process per card under the card's flock
cd /data/nfs/ruggsea/wt-beam-rerank
g=$1; run=$2; set=$3; beam=${4:-8}
CUDA_VISIBLE_DEVICES=$g flock /tmp/curve_watch_gpu$g.lock /data/nfs/ruggsea/historical-omr/.venv-gpu/bin/python ops/beam_nbest.py train/runs/$run $set tuning $beam > logs/nbest.$run.$set.log 2>&1
echo EXIT_CODE $? >> logs/nbest.$run.$set.log
