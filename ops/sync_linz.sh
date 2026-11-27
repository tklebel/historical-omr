#!/bin/bash
# Sync the code a Linz run reads (train/, eval/, ir/) from a NAMED COMMIT, never from loose files, and write the commit to .synced_commit on
# Linz, so that the manifest field code_commit is true (train/train_smt.py code_identity()). Nothing is deleted; the files that will be
# replaced are first saved in code_before_sync_<commit>.tar on Linz.
# usage: ops/sync_linz.sh <commit>
set -euo pipefail
c=$(git rev-parse --verify "$1^{commit}")
L=${LINZ_ROOT:-/data/fs201045/rl41113/historical-omr}
git archive "$c" train eval ir > /tmp/sync_$$.tar
tar -tf /tmp/sync_$$.tar | grep -v '/$' > /tmp/sync_$$.list
ssh musica-lnz "cd $L && tar -cf code_before_sync_${c:0:8}.tar --ignore-failed-read -T - 2>/dev/null; true" < /tmp/sync_$$.list
ssh musica-lnz "tar -xf - -C $L && echo $c > $L/.synced_commit" < /tmp/sync_$$.tar
rm -f /tmp/sync_$$.tar /tmp/sync_$$.list
echo "synced $c to $L"
