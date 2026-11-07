#!/bin/bash
# humdrum-data (github.com-0f536695) is a list of ~60 repos; the stage said downloaded but only the list repo was on disk (audit 11-07).
# Fetches every listed repo not already on disk, one at a time, through ingest.archive_fetch (allowlist, robots, budget, ledger).
cd /data/nfs/ruggsea/historical-omr
L=data/raw/github.com/humdrum-tools__humdrum-data@0636b5b901d6/.lists/LIST.txt
SKIP='josquin-research-project|pl-wnifc/humdrum-polish-scores|ccarh/essen-folksong-collection|SEILSdataset|polyrhythm-project'   # on disk already (jrp-scores, polish-scores, essen, SEILS, fds-scores)
awk -F'\t' '$1!~/^[!*]/ && NF>=3 {print $1"/"$2}' $L | sort -u | grep -Ev "$SKIP" | while read r; do
  d=$(echo $r | sed 's|/|__|'); ls -d data/raw/github.com/${d}@* >/dev/null 2>&1 && { echo "have $r"; continue; }
  echo "== $r"; .venv/bin/python -m ingest.archive_fetch git https://github.com/$r; echo "EXIT_CODE $? $r"
done
