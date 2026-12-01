#!/bin/bash
# The morning command: beam 8 + bar-sum rerank of one checkpoint on one eval set (tuning tier), then score.
# usage: ops/rerank.sh <run name under train/runs (last.pt + manifest.json)> <eval_set> [gpu=3]
# beam 8 decode (8 threads, card under its flock, resumable) -> ops/beam_rerank.py barsum -> frozen scorer (10 GB cap). Writes
#   train/runs/<run>.beam8/ (top-1) and train/runs/<run>.beam8rerank/ (reranked): pred/<set>.tuning.jsonl, decode.log, score.<set>.tuning.json,
#   and the harness results data/eval/results/<run>.beam8{,rerank}/<set>.tuning.json. Run the three sets in parallel on three cards: see ops/hero_decode.sh.
set -e
cd "$(dirname "$0")/.."
run=$1; set=$2; g=${3:-3}
PYG=${PYG:-/data/nfs/ruggsea/historical-omr/.venv-gpu/bin/python}; PYC=${PYC:-/data/nfs/ruggsea/historical-omr/.venv/bin/python}
mkdir -p logs
CUDA_VISIBLE_DEVICES=$g flock /tmp/curve_watch_gpu$g.lock $PYG ops/beam_nbest.py train/runs/$run $set tuning 8 > logs/nbest.$run.$set.log 2>&1
OUT_NAME=$run.beam8 $PYG ops/beam_rerank.py train/runs/$run $set tuning top1
OUT_NAME=$run.beam8rerank $PYG ops/beam_rerank.py train/runs/$run $set tuning barsum
for n in $run.beam8 $run.beam8rerank; do
  systemd-run --user --scope -q -p MemoryMax=10G $PYC train/predict_smt.py score train/runs/$n $set tuning $n 0 > logs/score.$n.$set.log 2>&1 &
done
wait; tail -qn 1 logs/score.$run.beam8.$set.log logs/score.$run.beam8rerank.$set.log | cut -c1-220
