#!/bin/bash
cd /data/nfs/ruggsea/historical-omr
for a in "zenodo 14692025" "zenodo 5084914" "git https://github.com/EA-Digifolk/iFolk" "git https://github.com/ruantos/Brazil-Gregorian-Chants-Project" "git https://github.com/musetrainer/library"; do
  echo "== $(date -u +%FT%TZ) $a"; .venv/bin/python -m ingest.archive_fetch $a 2>&1 | tail -n 4; echo "rc $?"
done
echo "== norbeck"; .venv/bin/python -m ingest.list_fetch norbeck.nu hn202601 data/sweep/acquire/lists/norbeck.nu-hn202601.json 2>&1 | tail -n 4
echo "== austradmusic"; .venv/bin/python -m ingest.list_fetch austradmusic.au allabc data/sweep/acquire/lists/austradmusic.au-allabc.json 2>&1 | tail -n 4
echo "EXIT_CODE done $(date -u +%FT%TZ)"
