#!/bin/bash
cd /data/nfs/ruggsea/historical-omr || exit 1
export PYTHONPATH=$PWD
for r in humdrum-tools/humdrum-data MALerLab/SejongMusic HugoSchtr/debussy-omr-dataset; do
  echo "$(date -u +%FT%TZ) git $r"; .venv/bin/python -m ingest.archive_fetch git https://github.com/$r; echo "$(date -u +%FT%TZ) exit $? $r"
done >> data/logs/dl/sweep_1101b.log 2>&1
