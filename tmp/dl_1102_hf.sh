#!/bin/bash
# HF datasets whose gate the manager accepted 11-02 (non-commercial licences)
cd /data/nfs/ruggsea/historical-omr || exit 1
export PYTHONPATH=$PWD
for r in jaCappella/jaCappella Wayne42/gangqinpu; do
  echo "$(date -u +%FT%TZ) hf $r"; .venv/bin/python ingest/repo_fetch.py hf-dataset $r; echo "$(date -u +%FT%TZ) exit $? $r"
done
echo ALL_DONE
