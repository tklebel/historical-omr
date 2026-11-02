#!/bin/bash
# convert the sources downloaded 11-01/11-02 (kern any spines + LMX, docs/MULTIPART.md), then the multi-part round trip
cd /data/nfs/ruggsea/historical-omr
for sid in $(cat tmp/conv_todo_1102.txt); do
  .venv/bin/python ops/convert_sources.py $sid --multipart --workers 2 > data/logs/conv_1102_$sid.log 2>&1; echo "$(date -u +%FT%TZ) $sid convert exit $?"
  [ -f data/converted/$sid/results_mp.jsonl ] && { .venv/bin/python ops/roundtrip_check.py $sid --suffix mp --workers 2 >> data/logs/conv_1102_$sid.log 2>&1; echo "$(date -u +%FT%TZ) $sid roundtrip exit $?"; }
done
echo ALL_DONE
