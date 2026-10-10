#!/bin/bash
# one row: id g file expr tests ; prints verbatim mutate.sh output with id, rc, seconds
IFS=$'\t' read -r id g file expr tests <<< "$1"
t0=$(date +%s); out=$(/data/nfs/ruggsea/historical-omr/ops/mutate.sh "$file" "$expr" $tests); rc=$?
echo "$id $g [rc=$rc, $(( $(date +%s) - t0 )) s] $out"
