#!/bin/bash
# 1 H100 at Linz: does the decode batch size change the 7B predictions? Re-decode the 624 pages first predicted at batch 16 (rows 1-624 of the run's pred file, the narrowest images) at batch 4
# into a copy of the run (checkpoint linked), then compare text by page id. usage: sbatch --export=ALL,CELL=vlm.a3.lmx.s0 jobs/musica/vlm_batchcheck.slurm
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 03:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/vlmbc.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh
cd $MUSICA_ROOT/historical-omr
source $MUSICA_ROOT/venvs/omr-vlm/bin/activate
export PYTHONUNBUFFERED=1 WANDB_MODE=disabled OMR_ATTN=eager
R=/scratch/fs201045/rl41113/omr-runs; src=$R/$CELL; dir=$R/$CELL.bs4check
mkdir -p $dir/pred; cp $src/manifest.json $dir/; ln -sf $src/last.pt $dir/last.pt
[ -s $dir/pred/olimpic-scanned.tuning.jsonl ] || tail -n +625 $src/pred/olimpic-scanned.tuning.jsonl > $dir/pred/olimpic-scanned.tuning.jsonl
python train/train_vlm.py decode $dir olimpic-scanned tuning --batch 4 || exit 1
python - <<PY
import json
a=[json.loads(l) for l in open("$src/pred/olimpic-scanned.tuning.jsonl")][:624]
b={}
for l in open("$dir/pred/olimpic-scanned.tuning.jsonl"):
    r=json.loads(l); b[r["page_id"]]=r
k="lmx" if "lmx" in a[0] else "ekern"
same=sum(1 for r in a if b.get(r["page_id"],{}).get(k)==r[k]); missing=sum(1 for r in a if r["page_id"] not in b)
print("first 624 pages: identical text at batch 16 and batch 4:", same, "of 624; missing", missing)
PY
