#!/bin/bash
# idempotent: builds the file list if missing (pages cached), then fetches (a finished destination is a no-op)
cd /data/nfs/ruggsea/historical-omr || exit 1
export PYTHONPATH=/data/nfs/ruggsea/historical-omr
[ -s tmp/clear1031/mustradlib_list.json ] || .venv/bin/python tmp/clear1031/must_list.py || exit 1
.venv/bin/python tmp/clear1031/lf2.py mustradlib.net airs tmp/clear1031/mustradlib_list.json
echo "exit $?"
