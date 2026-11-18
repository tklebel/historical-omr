#!/bin/bash
# 1 MiB against 4 MiB block size on the CC index (Manager 2026-11-16, D-2026-11-15-k): on hel, crawl 2021 only (artemis works on 2022-40 and does not touch 2021
# until it is done), phase A 20 parts at 1 MiB, phase B the next 20 parts at 4 MiB, then stop. Requests per part are counted afterwards from data/polite/probe_log.jsonl.
# usage: ops/hel_blocks_test.sh START_EPOCH CUTOFF_EPOCH   (start after 19:05Z; hel is ours only until 06:50Z)
cd "$(dirname "$0")/.." || exit 1
START=$1; CUT=$2
export OMR_DATA=$PWD/data/polite_hel
log=data/enumerations/cc_walled/hel_blocks_test.log
while [ "$(date +%s)" -lt "$START" ]; do sleep 20; done
done_lines() { cat data/enumerations/cc_walled/CC-MAIN-2021-*.done 2>/dev/null | sort -u | wc -l; }
run() {   # $1 block bytes, $2 parts to add
  [ $(( CUT - $(date +%s) )) -le 60 ] && return
  local start; start=$(done_lines); local t0; t0=$(date -u +%FT%TZ)
  OMR_CC_BLOCK=$1 setsid .venv/bin/python ops/cc_sample_crawls.py --years 2021 >> $log 2>&1 &
  local pid=$!   # own process group: the child cc_walled_hosts.py must die with the parent (11-16 orphan)
  while kill -0 $pid 2>/dev/null; do
    sleep 20
    if [ $(( $(done_lines) - start )) -ge $2 ] || [ "$(date +%s)" -ge "$CUT" ]; then kill -TERM -- -$pid; break; fi
  done
  wait $pid; echo "$(date -u +%FT%TZ) block=$1 from $t0 exit $? parts $(( $(done_lines) - start ))" >> data/enumerations/cc_walled/hel_blocks_phases.log
}
run 1048576 20
run 4194304 20
