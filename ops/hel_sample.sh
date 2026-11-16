#!/bin/bash
# Run the Common Crawl sample from hel (Manager 2026-11-16): phase 1 = 20 parts with 1 MiB blocks (test), phase 2 = 4 MiB blocks, stop at the cutoff.
# usage: ops/hel_sample.sh CUTOFF_EPOCH   (run in the project dir on hel; own breaker state in data/polite_hel; outputs on the shared NFS)
cd "$(dirname "$0")/.." || exit 1
CUT=$1
export OMR_DATA=$PWD/data/polite_hel
DONE=$(ls data/enumerations/cc_walled/CC-MAIN-2024-38.done)
log=data/enumerations/cc_walled/hel_sample.log
run() {   # $1 block bytes, $2 max parts (0 = until cutoff)
  local left=$(( CUT - $(date +%s) )); [ $left -le 60 ] && return
  start=$(wc -l < $DONE); t0=$(date -u +%FT%TZ)
  OMR_CC_BLOCK=$1 timeout -s TERM $left .venv/bin/python ops/cc_sample_crawls.py --years 2025 2024 2023 2022 2021 2020 >> $log 2>&1 &
  pid=$!
  while kill -0 $pid 2>/dev/null; do
    sleep 30
    if [ "$2" != 0 ] && [ $(( $(wc -l < $DONE) - start )) -ge $2 ]; then kill $pid; break; fi
  done
  wait $pid; echo "$(date -u +%FT%TZ) phase block=$1 from $t0 exit $? parts $(( $(wc -l < $DONE) - start ))" >> data/enumerations/cc_walled/hel_phases.log
}
run 1048576 20
run 4194304 0
