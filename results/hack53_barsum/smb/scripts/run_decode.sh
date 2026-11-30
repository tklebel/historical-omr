#!/bin/bash
# Decode one checkpoint on SMB dev2: greedy + beam-8 n-best in NSH shards on one GPU. Usage: run_decode.sh <name> <ckpt> <gpu> [nshards]
set -u
cd /data/nfs/tims/historical-omr-errors/ceil_h53_smb
NAME=$1; export CKPT=$2; GPU=$3; NSH=${4:-8}
export MAN=/data/nfs/tims/historical-omr-errors/ceil_h53_smb/out/manifest_smb_remapped.jsonl
export CUDA_VISIBLE_DEVICES=$GPU
PY=/data/nfs/tims/historical-omr-errors/ceil_beam/env/venv/bin/python
mkdir -p out/$NAME logs
$PY scripts/decode_nbest.py greedy out/$NAME/greedy.jsonl > logs/$NAME.greedy.log 2>&1 &
for i in $(seq 0 $((NSH-1))); do
  $PY scripts/decode_nbest.py beam 8 $i $NSH out/$NAME/beam8.s$i.jsonl > logs/$NAME.beam.s$i.log 2>&1 &
done
wait
cat out/$NAME/beam8.s*.jsonl > out/$NAME/beam8.jsonl
echo "DONE $NAME greedy $(wc -l < out/$NAME/greedy.jsonl) beam $(wc -l < out/$NAME/beam8.jsonl)" > out/$NAME/DECODE_DONE
