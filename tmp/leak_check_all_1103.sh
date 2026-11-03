#!/bin/bash
cd /data/nfs/ruggsea/historical-omr
R=/data/nfs/ruggsea/historical-omr
LOG=data/logs/leak_check_1103.log
: > $LOG
for id in $(cat tmp/g6_sources_1103.txt); do
  systemd-run --user --quiet --wait --pipe --working-directory=$R -p MemoryMax=8G nice -n 10 ionice -c3 $R/.venv/bin/python $R/ops/leak_check_sources.py $id 12 >> $LOG 2>&1 || echo "$id FAILED" >> $LOG
done
echo ALL_DONE >> $LOG
