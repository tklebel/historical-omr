#!/bin/bash
# Run one command on a hel card inside our night window (18:00-05:50 UTC; hel is Hussam's 08:00-20:00 Vienna).
# usage (on hel): jobs/hel_run.sh <card> <log> <command...>   -> log ends with "EXIT_CODE n".
# A watchdog stops the command at 05:50 UTC (SIGTERM; train_smt.py resumes from last.pt on the next night).
card=$1 log=$2; shift 2
cd /data/nfs/ruggsea/historical-omr
# A07: no issue = no GPU. Caller sets OMR_ISSUE and OMR_PREREG (train/prereg/<stage>.json).
if ! reason=$(.venv/bin/python ops/gpu_gate.py "${OMR_ISSUE:-0}" "${OMR_PREREG:-none}" 2>&1); then echo "refused (A07): $reason" >> "$log"; exit 4; fi
h=$(date -u +%H%M); if [ "$h" -ge 0550 ] && [ "$h" -lt 1800 ]; then echo "refused: outside 18:00-05:50 UTC" >> "$log"; exit 3; fi
end=$(date -u -d "$( [ "$h" -ge 1800 ] && echo tomorrow ) 05:50" +%s)
export OMR_JOB="hel:$card:$$" CUDA_VISIBLE_DEVICES=$card WANDB_ENTITY=ruggero WANDB_PROJECT=historical-omr
"$@" >> "$log" 2>&1 &
pid=$!
while kill -0 $pid 2>/dev/null; do
  if [ "$(date -u +%s)" -ge "$end" ]; then echo "05:50 UTC: stopping pid $pid" >> "$log"; kill -TERM $pid; fi
  sleep 30
done
wait $pid; echo "EXIT_CODE $?" >> "$log"
