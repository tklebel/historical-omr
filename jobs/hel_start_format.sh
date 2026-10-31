#!/bin/bash
# Stage 2 format runs (issue #34) on hel, every night until both queues are done. Hel is Hussam's 08:00-20:00 Europe/Vienna (hel_run.sh enforces it and stops the
# whole process group at 07:50 Vienna). Card 1 starts at 20:00 Vienna; card 0 when it shows under 300 MiB (persona-sweep may hold it first).
# Run on hel: setsid nohup jobs/hel_start_1c.sh > /tmp/hel_start_1c.out 2>&1 < /dev/null &
cd /data/nfs/ruggsea/historical-omr
export OMR_ISSUE=34 OMR_PREREG=train/prereg/stage2_format.json
# hel has no ~/.netrc and no gh: W&B key from the shared netrc, issue state from data/gate_stamps (ops/gpu_gate.py --stamp on artemis)
export WANDB_API_KEY=$(awk '$1=="password"{print $2; exit}' /data/nfs/ruggsea/.netrc)
in_window() { h=$(TZ=Europe/Vienna date +%H%M); [ "$((10#$h))" -ge 2000 ] || [ "$((10#$h))" -lt 750 ]; }
done_count() { cat jobs/hel_queue.$1.log 2>/dev/null | grep -c "format.* done"; }
for night in 1 2 3 4 5; do
  until in_window; do sleep 60; done
  jobs/hel_queue.sh 1 jobs/queue_format.card1.txt &
  until in_window && [ "$(nvidia-smi -i 0 --query-gpu=memory.used --format=csv,noheader,nounits)" -lt 300 ]; do sleep 120; done
  jobs/hel_queue.sh 0 jobs/queue_format.card0.txt &
  wait
  [ "$(done_count 0)" -ge 3 ] && [ "$(done_count 1)" -ge 3 ] && break
done
