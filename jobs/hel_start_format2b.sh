#!/bin/bash
# Stage 2 extra runs (DECISIONS D-2026-11-04-b, -c): LMX seeds 0-4 and kern-then-LMX seeds 3-4 on the cleaned selection at 8,000 lines x 40,000 steps (7 runs), then the short-budget SMT rows (2,000 steps, 9 runs). Night of 11-04 on hel card 0 after any other job on the card ends.
# Run on hel: setsid nohup jobs/hel_start_format2b.sh > /tmp/hel_start_format2b.out 2>&1 < /dev/null &
cd /data/nfs/ruggsea/historical-omr
export OMR_ISSUE=34 OMR_PREREG=train/prereg/stage2_format_c.json HEL_STOP_UTC=05:50
WANDB_API_KEY=$(awk '$1=="password"{print $2; exit}' /data/nfs/ruggsea/.netrc); export WANDB_API_KEY
in_window() { h=$(date -u +%H%M); [ "$((10#$h))" -ge 1900 ] || [ "$((10#$h))" -lt 550 ]; }   # our night: 19:00Z to 05:50Z (manager: hel card 0 ends 05:50Z)
free_card() { [ "$(nvidia-smi -i 0 --query-gpu=memory.used --format=csv,noheader,nounits)" -lt 300 ]; }
for night in 1 2; do
  until in_window && free_card; do sleep 120; done
  .venv/bin/python ops/gpu_gate.py 34 $OMR_PREREG --stamp | tail -1   # the A07 stamp lasts 24 h: refresh at the start of the night (11-03 lesson)
  jobs/hel_queue.sh 0 jobs/queue_format2b.card0.txt
  [ "$(grep -c "done$" jobs/hel_queue.0.log)" -gt 0 ] && n=$(grep -c "format2.olimpic8k.lmx.s4 done\|short.olimpic8k.kern.s2 done" jobs/hel_queue.0.log) && [ "$n" -ge 2 ] && break
done
