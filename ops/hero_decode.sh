#!/bin/bash
# The morning decode: beam 8 + bar-sum rerank (Tim rule) on one run folder, three sets, one card per set in parallel, then scoring.
# usage: ops/hero_decode.sh <run name under train/runs, with last.pt and manifest.json> [gpus="0 1 2"]   (run from /data/nfs/ruggsea/wt-beam-rerank or any checkout with this file)
# writes train/runs/decode.beam8rerank.<run>/{manifest.json,decode.log,pred/<set>.tuning.jsonl} (the layout predict_smt.py score reads), then scores each set as
# model decode.beam8rerank.<run> with the frozen scorer under a 10 GB cap. Idempotent: the n-best decode resumes, the rerank rewrites.
set -e
cd "$(dirname "$0")/.."
run=$1; gpus=(${2:-0 1 2}); sets=(olimpic-scanned smb-dev2 olimpic-drawn)
PYG=${PYG:-/data/nfs/ruggsea/historical-omr/.venv-gpu/bin/python}; PYC=${PYC:-/data/nfs/ruggsea/historical-omr/.venv/bin/python}
mkdir -p logs
for i in 0 1 2; do
  ( g=${gpus[$((i % ${#gpus[@]}))]}; s=${sets[$i]}
    CUDA_VISIBLE_DEVICES=$g flock /tmp/curve_watch_gpu$g.lock $PYG ops/beam_nbest.py train/runs/$run $s tuning 8 > logs/nbest.$run.$s.log 2>&1
    $PYG ops/beam_rerank.py train/runs/$run $s tuning barsum ) &
done
wait
n=decode.beam8rerank
for s in "${sets[@]}"; do
  systemd-run --user --scope -q -p MemoryMax=10G $PYC train/predict_smt.py score train/runs/$n.$run $s tuning $n.$run 0 > logs/score.$n.$run.$s.log 2>&1 &
done
wait; tail -qn 1 logs/score.$n.$run.*.log | cut -c1-200
