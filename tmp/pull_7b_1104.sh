#!/bin/bash
# copy the two 7B HF caches from GSC1 to the artemis NFS hf cache (network cap 12 MB/s), for timing runs on hel
set -e
for m in models--Qwen--Qwen2.5-VL-7B-Instruct models--allenai--olmOCR-2-7B-1025; do
  rsync -a --bwlimit=12000 gsc1:/cl_tmp/lazzaron/hf-cache/hub/$m /data/nfs/ruggsea/hf-cache/hub/
  echo "$(date -u +%FT%TZ) $m copied"
done
echo ALL_DONE
