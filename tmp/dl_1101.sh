#!/bin/bash
cd /data/nfs/ruggsea/historical-omr || exit 1
export PYTHONPATH=$PWD
PY=.venv/bin/python
L=data/logs/dl/sweep_1101.log
( for r in m-july/jianpu-omr-datasets dhmit/Ottoman-Sarki sseki27skt/GagakuXML lukewys/Guqin-Dataset HugoSchtr/debussy-omr-dataset MALerLab/SejongMusic humdrum-tools/humdrum-data; do
    echo "$(date -u +%FT%TZ) git $r"; $PY -m ingest.archive_fetch git https://github.com/$r; echo "$(date -u +%FT%TZ) exit $? $r"
  done ) >> $L 2>&1 &
( echo "$(date -u +%FT%TZ) hf Caesium-132/chinese-jianpu-corpus"; $PY ingest/repo_fetch.py hf-dataset Caesium-132/chinese-jianpu-corpus; echo "$(date -u +%FT%TZ) exit $?" ) >> data/logs/dl/sweep_1101_hf.log 2>&1 &
wait
