#!/bin/bash
# Start the stage 1c queues on both hel cards when the night window opens (18:00 UTC). Run on hel: setsid nohup jobs/hel_start_1c.sh &
cd /data/nfs/ruggsea/historical-omr
while [ "$(date -u +%H%M)" -lt 1800 ] || [ "$(date -u +%H%M)" -ge 2359 ]; do sleep 60; done
export OMR_ISSUE=33 OMR_PREREG=train/prereg/stage1c.json
setsid nohup jobs/hel_queue.sh 0 jobs/queue_stage1c.card0.txt > /dev/null 2>&1 &
setsid nohup jobs/hel_queue.sh 1 jobs/queue_stage1c.card1.txt > /dev/null 2>&1 &
