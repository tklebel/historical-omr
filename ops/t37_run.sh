#!/bin/bash
# usage: t37_run.sh <tool> <exe> <workers> <cpu0> [shard i/n]   (new oemer/homr starts, 4 threads per image; manager 11-22: at most 24 processes on 96 cores, never cores 348-355)
cd /data/nfs/ruggsea/historical-omr
export CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=4 MKL_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 ORT_INTRA=4 PYTHONUNBUFFERED=1 CPU0=$4
export PYTHONPATH=/data/nfs/ruggsea/historical-omr/ops/ort_threads${PYTHONPATH:+:$PYTHONPATH}
[ -n "$5" ] && export SHARD=$5
U=t37b-$1-${5//\//of}
exec systemd-run --user --scope --unit=$U -p MemoryMax=20G .venv/bin/python ops/run_$1.py $2 data/tmp_t37/out_$1 $3 1200
