#!/bin/bash
# Stage 2 arm (c) runs (issue #34, prereg stage2_format_c) on hel tonight: card 0 queue kernlmx.s0, s2; card 1 queue kernlmx.s1. Each card starts when it shows
# under 300 MiB inside the night window (Hussam has hel 08:00-20:00 Vienna; hel_run.sh enforces it and stops at 07:50 Vienna). Two nights at most.
# Run on hel: setsid nohup jobs/hel_start_c.sh > /tmp/hel_start_c.out 2>&1 < /dev/null &
cd /data/nfs/ruggsea/historical-omr
export HEL_STOP_UTC=05:50
export OMR_ISSUE=34 OMR_PREREG=train/prereg/stage2_format_c.json
export WANDB_API_KEY=$(awk '$1=="password"{print $2; exit}' /data/nfs/ruggsea/.netrc)
in_window() { h=$(TZ=Europe/Vienna date +%H%M); [ "$((10#$h))" -ge 2000 ] || [ "$((10#$h))" -lt 750 ]; }
free_card() { [ "$(nvidia-smi -i $1 --query-gpu=memory.used --format=csv,noheader,nounits)" -lt 300 ]; }
done_all() { for s in 0 1 2; do grep -q "EXIT_CODE 0" train/runs/format2.olimpic8k.kernlmx.s$s/decode.log 2>/dev/null || return 1; done; }
for night in 1 2; do
  for c in 0; do
    ( until in_window && free_card $c; do sleep 120; done; jobs/hel_queue.sh $c jobs/queue_format2.card$c.txt ) &
  done
  wait
  done_all && break
done
