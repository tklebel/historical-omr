#!/bin/bash
# clones that overran the 4x reservation on 11-01 (stopped and deleted, logged as exit 0), again with a 20x reservation; then the fuga zenodo record
cd /data/nfs/ruggsea/historical-omr || exit 1
export PYTHONPATH=$PWD OMR_GIT_FACTOR=20
for r in lukewys/Guqin-Dataset MALerLab/SejongMusic polyrhythm-project/fds-scores juyaolongpaul/Bach_chorale_FB; do
  echo "$(date -u +%FT%TZ) git $r"; .venv/bin/python -m ingest.archive_fetch git https://github.com/$r; echo "$(date -u +%FT%TZ) exit $? $r"
done
echo "$(date -u +%FT%TZ) zenodo 15864673"; .venv/bin/python -m ingest.archive_fetch zenodo 15864673; echo "$(date -u +%FT%TZ) exit $? zenodo 15864673"
echo ALL_DONE
