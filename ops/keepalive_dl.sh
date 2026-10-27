#!/bin/bash
# Prints one line per fetcher: OK, or DEAD/STALE with the restart already done. Safe to run repeatedly.
# alive = a python process whose args contain the host and list file; growing = data/polite/<host>.json touched in the last 20 min.
cd /data/nfs/ruggsea/historical-omr || exit 1
export PYTHONPATH=$PWD
while read -r host ident list; do
  alive=$(ps -eo pid,args --no-headers | awk -v h="$host" '$2 ~ /python/ && $3 ~ /lf2.py/ && $4==h {print $1}' | head -1)
  fresh=$(find data/polite/$host.json -mmin -20 2>/dev/null)
  if [ -n "$alive" ] && [ -n "$fresh" ]; then echo "OK $host pid $alive"; continue; fi
  [ -n "$alive" ] && { echo "STALE $host pid $alive (no request in 20 min; left running, check by hand)"; continue; }
  nohup setsid .venv/bin/python tmp/clear1031/lf2.py "$host" "$ident" "$list" >> "tmp/clear1031/${ident}_fetch.log" 2>&1 < /dev/null &
  echo "DEAD $host restarted"
done <<'L'
musicatradicional.imf.csic.es pieces tmp/clear1031/imf_list.json
singpraises.net tunes tmp/clear1031/singpraises_list.json
L
