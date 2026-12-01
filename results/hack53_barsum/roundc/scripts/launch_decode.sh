#!/bin/bash
# greedy + beam8 (8 shards) for one checkpoint on GPU 1
R=$1
cd /data/nfs/tims/historical-omr-errors/ceil_h53_roundc
export CKPT=/data/nfs/tims/historical-omr-errors/ceil_beam/ckpt/$R/last.pt CUDA_VISIBLE_DEVICES=1
PY=/data/nfs/tims/historical-omr-errors/ceil_beam/env/venv/bin/python
mkdir -p out/$R
$PY scripts/decode_nbest.py greedy out/$R/greedy.jsonl > logs/$R.greedy.log 2>&1 &
for i in 0 1 2 3 4 5 6 7; do $PY scripts/decode_nbest.py beam 8 $i 8 out/$R/beam8.s$i.jsonl > logs/$R.beam8.s$i.log 2>&1 & done
wait
echo DONE > logs/$R.decode.done
