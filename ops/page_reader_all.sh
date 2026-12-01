#!/bin/bash
# One command per model: page reader (homr cutter + our line reader) on smb-dev2-pages, musicorpus-val, Lieder dev, Quartets dev, scored with the frozen
# scorer under <model_name> (e.g. musvit40k.ft.pr). Prints the time of every set. The system boxes are cached (eval_pages/smb-dev2-pages/results/*.systems.json,
# found once with homr: model independent), so homr is not run again; crops are cached in data/tmp_pagereader/crops.
# usage: ops/page_reader_all.sh <run_dir> <model_name> <seed>        e.g. ops/page_reader_all.sh train/runs/hero1.s0 hero1.pr 0
#        HARNESS=0 ops/page_reader_all.sh ...   test run, writes no result file
#        SETS="openscore-lieder-camera-dev" ops/page_reader_all.sh ...   restricts the sets
# A set whose data/eval/<set>/manifest.jsonl does not exist yet is scored with the manifest scorer only (no result file). Decodes use any artemis card 0-3 with
# >= 12 GB free (one process per card, flock /tmp/curve_watch_gpu<i>.lock), else CPU.
set -u
export OMP_NUM_THREADS=8   # threads capped at 8
RUN=$(readlink -f "$1"); MODEL=$2; SEED=$3
ROOT=$(cd "$(dirname "$0")/.." && pwd); cd "$ROOT"
MAIN=/data/nfs/ruggsea/historical-omr
PY=$MAIN/.venv/bin/python; PYG=$MAIN/.venv-gpu/bin/python
CACHE=$ROOT/eval_pages/smb-dev2-pages/results
WORK=$MAIN/data/tmp_pagereader; mkdir -p "$WORK/$MODEL"
SETS=${SETS:-"smb-dev2-pages musicorpus-val openscore-lieder-camera-dev openscore-quartets-camera-dev"}
declare -A SYS=([smb-dev2-pages]=smb-dev2-pages [musicorpus-val]=musicorpus-val [openscore-lieder-camera-dev]=lieder-dev [openscore-quartets-camera-dev]=quartets-dev)
run() { systemd-run --user --scope -q -p MemoryMax=20G "$@"; }

decode_gpu_or_cpu() {   # args: manifest systems crops out
  for attempt in 1 2 3; do
    for i in 0 1 2 3; do
      free=$(nvidia-smi -i $i --query-gpu=memory.free --format=csv,noheader,nounits)
      if [ "$free" -ge 12000 ]; then
        exec 9>/tmp/curve_watch_gpu$i.lock
        if flock -n 9; then
          echo "  decode on GPU $i"; OMP_NUM_THREADS=8 CUDA_VISIBLE_DEVICES=$i run $PYG -I ops/page_reader.py decode "$RUN" "$@" | tail -n 1; return
        fi
        exec 9>&-
      fi
    done
    sleep 20
  done
  echo "  decode on CPU (no free card)"; CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 run $PYG -I ops/page_reader.py decode "$RUN" "$@" | tail -n 1
}

for set in $SETS; do
  t0=$(date +%s)
  man=$MAIN/data/eval/$set/manifest.jsonl
  [ -f "$man" ] || man=$ROOT/eval_pages/smb-dev2-pages/manifest.jsonl   # smb-dev2-pages before the set is created
  sysf=$CACHE/${SYS[$set]}.systems.json; out=$WORK/$MODEL/$set
  mkdir -p "$out"; echo "== $set (manifest $man)"
  decode_gpu_or_cpu "$man" "$sysf" "$WORK/crops/$set" "$out/systems.jsonl"
  run $PY -I ops/page_reader.py join "$RUN" "$sysf" "$out/systems.jsonl" "$out/pred" | tail -n 1
  run $PY -I ops/page_reader.py score "$man" "$out/pred" "$out/score_manifest.json" --systems "$sysf" | tail -n 1 | cut -c1-300   # also finds pages musicdiff crashes on
  if [ "${HARNESS:-1}" = 0 ]; then echo "  HARNESS=0: no result file written (test run)"
  elif [ -f "$MAIN/data/eval/$set/manifest.jsonl" ]; then
    run $PY -I ops/page_reader.py score-harness "$MODEL" "$set" "$SEED" "$out/pred" --crash-list "$out/score_manifest.json" | tail -n 1
  else
    echo "  data/eval/$set does not exist: manifest scorer only"
  fi
  echo "  time $(( $(date +%s) - t0 )) s"
done
