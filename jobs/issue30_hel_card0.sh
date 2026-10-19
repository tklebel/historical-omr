#!/bin/bash
# issue #30: both queue files one after the other on hel card 0 (card 1 is Hussam's tonight)
R=/data/nfs/ruggsea/historical-omr
for q in card0 card1; do
  [ "$(date -u +%H%M)" -ge 0330 ] && [ "$(date -u +%H)" -lt 12 ] && { echo "$(date -u +%FT%TZ) too late for $q" >> $R/tmp/wt-b34fce0/jobs/hel_queue.0.log; break; }
  $R/jobs/hel_queue_at.sh 0 $R/jobs/queue_issue30.$q.txt $R/tmp/wt-b34fce0
done
