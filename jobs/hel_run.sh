#!/bin/bash
# Run one command on a hel card inside our night window: Hussam has hel 08:00-20:00 Europe/Vienna (DST-aware), we stop 10 min before his
# 08:00 (07:50 Vienna = 06:50 UTC in winter). On stop the WHOLE process group is killed (a child that left the group survived the old stop).
# usage (on hel): jobs/hel_run.sh <card> <log> <command...>   -> log ends with "EXIT_CODE n".  HEL_NOW=HHMM overrides the Vienna clock (tests).
card=$1 log=$2; shift 2
cd /data/nfs/ruggsea/historical-omr
# A07: no issue = no GPU. Caller sets OMR_ISSUE and OMR_PREREG (train/prereg/<stage>.json).
if ! reason=$(.venv/bin/python ops/gpu_gate.py "${OMR_ISSUE:-0}" "${OMR_PREREG:-none}" 2>&1); then echo "refused (A07): $reason" >> "$log"; exit 4; fi
h=${HEL_NOW:-$(TZ=Europe/Vienna date +%H%M)}
if [ "$((10#$h))" -ge 750 ] && [ "$((10#$h))" -lt 2000 ]; then echo "refused: outside Vienna 20:00-07:50" >> "$log"; exit 3; fi
if [ -n "$HEL_NOW" ]; then end=$(( $(date -u +%s) + ${HEL_END_IN:-3600} )); else end=$(TZ=Europe/Vienna date -d "$( [ "$((10#$h))" -ge 2000 ] && echo tomorrow ) 07:50" +%s); fi
# optional earlier stop (UTC, HH:MM), e.g. HEL_STOP_UTC=05:50 when another engine starts then; the next run resumes from last.pt
if [ -n "$HEL_STOP_UTC" ]; then cap=$(date -u -d "$HEL_STOP_UTC" +%s); [ "$cap" -le "$(date -u +%s)" ] && cap=$(date -u -d "tomorrow $HEL_STOP_UTC" +%s); [ "$cap" -lt "$end" ] && end=$cap; fi
export OMR_JOB="hel:$card:$$" CUDA_VISIBLE_DEVICES=$card WANDB_ENTITY=ruggero WANDB_PROJECT=historical-omr
setsid "$@" >> "$log" 2>&1 &
pid=$!
while kill -0 $pid 2>/dev/null; do
  if [ "$(date -u +%s)" -ge "$end" ]; then
    members=$(ps -eo pid,pgid | awk -v g=$pid '$2==g{print $1}' | tr '\n' ' ')
    echo "stop time: SIGTERM to process group $pid (pids: $members)" >> "$log"
    kill -TERM -- -$pid
    for i in 1 2 3 4 5 6; do kill -0 $pid 2>/dev/null || break; sleep 5; done
    kill -0 $pid 2>/dev/null && { echo "still alive after 30 s: SIGKILL to group $pid" >> "$log"; kill -KILL -- -$pid; }
    break
  fi
  sleep 5
done
wait $pid; echo "EXIT_CODE $?" >> "$log"
