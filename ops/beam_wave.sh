#!/bin/bash
# usage: ops/beam_wave.sh <base run name> <eval_set>   : rerank variants from the finished n-best file, then score the 5 outputs (3 at a time, 10 GB cap each)
cd /data/nfs/ruggsea/wt-beam-rerank
b=$1; s=$2; PYG=/data/nfs/ruggsea/historical-omr/.venv-gpu/bin/python; PYC=/data/nfs/ruggsea/historical-omr/.venv/bin/python
for v in top1 barsum barsum_nobars alina alinakey; do $PYG ops/beam_rerank.py train/runs/$b $s tuning $v; done
sc() { n=$1; systemd-run --user --scope -q -p MemoryMax=10G $PYC train/predict_smt.py score train/runs/$n.$b $s tuning $n.$b 0 > logs/score.$n.$b.$s.log 2>&1; }
sc decode.beam8 & sc decode.beam8rerank & sc decode.beam8rerankkey & wait
sc decode.beam8rerankfree & sc decode.beam8rerankalina & wait
echo WAVE_DONE $b $s >> logs/wave.log
