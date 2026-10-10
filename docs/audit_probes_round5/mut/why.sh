#!/bin/bash
# show which test fails for one row (id g file expr tests)
IFS=$'\t' read -r id g file expr tests <<< "$1"
w=$(mktemp -d); rsync -a /tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/r5/tree/ $w/
sed -i "$expr" "$w/$file"; cd $w
out=$(timeout 200 /data/nfs/ruggsea/historical-omr/.venv/bin/python -m pytest -q -x -p no:cacheprovider $tests 2>&1 | grep -E "^(FAILED|ERROR)|Error:" | head -2)
echo "$id: $out" | cut -c1-260; rm -rf $w
