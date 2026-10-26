#!/bin/bash
# idempotent: builds the file list if missing (pages cached, Crawl-delay 10 s), then fetches (a finished destination is a no-op)
cd /data/nfs/ruggsea/historical-omr || exit 1
export PYTHONPATH=/data/nfs/ruggsea/historical-omr
[ -s tmp/clear1031/imf_list.json ] || .venv/bin/python tmp/clear1031/imf_list.py || exit 1
.venv/bin/python tmp/clear1031/lf2.py musicatradicional.imf.csic.es pieces tmp/clear1031/imf_list.json
echo "exit $?"
