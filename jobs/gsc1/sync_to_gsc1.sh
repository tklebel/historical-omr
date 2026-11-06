#!/bin/bash
# Run on artemis. Copies the minimal tree for jobs/gsc1/vlm_train.sbatch and decode_confirm.sbatch to GSC1 /cl_tmp/lazzaron/historical-omr.
# Images in the jsonl/manifest rows are absolute artemis paths and train_smt.load_image uses them as given (and may not be edited),
# so the GSC1 copies of the three jsonl files get the prefix rewritten (same as the earlier manifest copy there). Sources are untouched.
# Needs: ~1.4 GB for 16,862 images (14,390 olimpic-synthetic lines + 2,472 olimpic-scanned tuning/confirm), code, the SMT repo (imports only).
set -euo pipefail
cd /data/nfs/ruggsea/historical-omr
SRC=/data/nfs/ruggsea/historical-omr/ DST=${DST:-/cl_tmp/lazzaron/historical-omr/} H=${H:-gsc1}   # MUSICA: H=musica-lnz DST=/data/fs201045/rl41113/historical-omr/
T=$(mktemp -d); trap 'rm -rf $T' EXIT
python3 - "$T" <<'P'
import json, sys
R = "/data/nfs/ruggsea/historical-omr/"
ims = set()
for f in ["data/datasets/olimpic-synthetic-norm/train.jsonl", "data/datasets/olimpic-synthetic-lmx/train.jsonl", "data/eval/olimpic-scanned/manifest.jsonl"]:
    ims |= {json.loads(l)["image"] for l in open(R + f)}
assert all(i.startswith(R) for i in ims)
open(sys.argv[1] + "/images.txt", "w").write("\n".join(sorted(i[len(R):] for i in ims)) + "\n")
P
for f in data/datasets/olimpic-synthetic-norm/train.jsonl data/datasets/olimpic-synthetic-lmx/train.jsonl data/eval/olimpic-scanned/manifest.jsonl; do
  mkdir -p "$T/rw/$(dirname $f)"; sed "s#$SRC#$DST#g" $f > "$T/rw/$f"; done
cat > $T/files.txt <<L
data/datasets/olimpic-synthetic/leak_check.json
data/datasets/olimpic-synthetic/work_exclusion.json
data/datasets/olimpic-synthetic-norm/leak_check.json
data/datasets/olimpic-synthetic-norm/work_exclusion.json
data/raw/git/smt
jobs/gsc1
L
ls train/*.py train/vocab*.json train/AGENTS.md >> $T/files.txt
RS="rsync -ar --bwlimit=12000 -e ssh"
$RS --files-from=$T/images.txt $SRC $H:$DST
$RS --files-from=$T/files.txt --exclude=.git --exclude=__pycache__ $SRC $H:$DST
$RS $T/rw/data/ $H:${DST}data/    # rewritten jsonl last
echo SYNC_DONE
