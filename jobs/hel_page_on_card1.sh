#!/bin/bash
# Tonight card 0 is persona-sweep's until 06:40Z, so the "page" queue runs on card 1 after the "pagetext" queue (same env as hel_start_1c.sh).
# Run on hel: setsid nohup jobs/hel_page_on_card1.sh > /tmp/hel_page_on_card1.out 2>&1 < /dev/null &
cd /data/nfs/ruggsea/historical-omr
export OMR_ISSUE=33 OMR_PREREG=train/prereg/stage1c.json
export WANDB_API_KEY=$(awk '$1=="password"{print $2; exit}' /data/nfs/ruggsea/.netrc)
until [ "$(grep -c 'stage1c.* done' jobs/hel_queue.1.log)" -ge 3 ]; do sleep 120; done
jobs/hel_queue.sh 1 jobs/queue_stage1c.card0.txt
