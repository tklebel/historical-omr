#!/bin/bash
# one catalogue relist for omr-requeue: done marker on exit 0 (listed) or 3 (robots/wall: terminal); anything else restarts the unit
cd /data/nfs/ruggsea/historical-omr
[ -e data/enumerations/.done/$1 ] && exit 0
.venv/bin/python ops/list_catalogue.py "$1" --max-pages 2000 > "tmp/crawl_logs/$1.log" 2>&1
rc=$?
if [ $rc = 0 ] || [ $rc = 3 ]; then touch "data/enumerations/.done/$1"; fi
exit 0
