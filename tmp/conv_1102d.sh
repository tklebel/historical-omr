#!/bin/bash
# first pass (xml/, kern, lmx), then multi-part pass and round trip; the 11-02 first attempt ran only the multi-part pass and stopped on "no xml"
cd /data/nfs/ruggsea/historical-omr
for sid in $(cat tmp/conv_todo_1102d.txt); do
  .venv/bin/python ops/convert_sources.py $sid --workers 2 > data/logs/conv_1102_$sid.log 2>&1; echo "$(date -u +%FT%TZ) $sid convert exit $?"
  .venv/bin/python ops/convert_sources.py $sid --multipart --workers 2 >> data/logs/conv_1102_$sid.log 2>&1; echo "$(date -u +%FT%TZ) $sid multipart exit $?"
  [ -f data/converted/$sid/results_mp.jsonl ] && { .venv/bin/python ops/roundtrip_check.py $sid --suffix mp --workers 2 >> data/logs/conv_1102_$sid.log 2>&1; echo "$(date -u +%FT%TZ) $sid roundtrip exit $?"; }
done
echo ALL_DONE
