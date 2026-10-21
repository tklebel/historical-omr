#!/bin/bash
# One labelling chunk end to end: cut -> copy to Linz -> label job -> wait -> copy labels back -> delete the Linz chunk.
# usage: chunk_cycle.sh <chunk id> <n pages> <internet_archive|bsb_mdz>   Safe to rerun: stops early if the labels exist, reuses a cut chunk.
# Run it under systemd-run --user (MemoryMax=16G, MemorySwapMax=0, WorkingDirectory=project). Polls Linz once per 10 min.
set -euo pipefail
chunk=$1; n=$2; lib=$3
cd /data/nfs/ruggsea/historical-omr
labels=data/pagecls/labels/$chunk.jsonl
[ -s "$labels" ] && { echo "$labels exists"; exit 0; }
[ -f data/pagecls/chunks/$chunk/manifest.jsonl ] || .venv/bin/python jobs/pagecls/prep_chunk.py "$chunk" "$n" "$lib"
rows=$(wc -l < data/pagecls/chunks/$chunk/manifest.jsonl)
R=/data/fs201045/rl41113/pagecls
rsync -a data/pagecls/chunks/$chunk musica-lnz:$R/chunks/
tries=0
while :; do
  job=$(ssh musica-lnz "source ~/musica-env.sh; cd $R; sbatch --parsable --export=ALL,CHUNK=$chunk label_chunk.slurm 2>/dev/null" | tail -1 | cut -d';' -f1)
  echo "$(date -u +%FT%TZ) $chunk: $rows pages, Linz job $job"
  while :; do
    sleep 600
    state=$(ssh musica-lnz "source ~/musica-env.sh; sacct -n -X -P -j $job -o State" | head -1)
    echo "$(date -u +%FT%TZ) $job $state"
    case "$state" in COMPLETED|NODE_FAIL*) break;; PENDING*|RUNNING*|"") ;; *) echo "job $job ended $state"; exit 1;; esac
  done
  [ "$state" = COMPLETED ] && break
  tries=$((tries+1)); [ $tries -lt 3 ] || { echo "NODE_FAIL 3 times"; exit 1; }   # a node died under the job: resubmit
done
scp -q musica-lnz:$R/chunks/$chunk/labels.jsonl "$labels.part"
[ "$(wc -l < "$labels.part")" = "$rows" ] || { echo "label rows != $rows"; exit 1; }
mv "$labels.part" "$labels"
ssh musica-lnz "rm -rf $R/chunks/$chunk"
echo "$(date -u +%FT%TZ) $chunk done: $rows labels"
