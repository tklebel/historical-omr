#!/bin/bash
# wayback refuses connections in bursts: retry the whole (resumable) list_fetch a few times
cd /data/nfs/ruggsea/historical-omr
export PYTHONPATH=$PWD
for t in 1 2 3 4 5; do
  .venv/bin/python -m ingest.list_fetch web.archive.org ricercar-croatia-mei tmp/dl1101/ricercar_mei_list.json && exit 0
  echo "attempt $t failed, sleeping 300 s"; sleep 300
done
exit 1
