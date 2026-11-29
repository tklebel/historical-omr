#!/bin/bash
# Rescore of the stage 1b runs under the current scoring code: decode the tuning part again with the current decoder path for the 8 runs whose last.pt exists
# (n32000.s0 is missing). New run folders redecode.stage1b.*: manifest copy + symlink to last.pt; the old pred files stay untouched.
# usage: sbatch --nice=100 --dependency=after:229208:229209:229899 -J stage1b-redecode jobs/musica/redecode_stage1b.slurm   (D-2026-11-27-aj)
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 03:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/redecode_stage1b.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
cd /data/fs201045/rl41113/historical-omr
export PYTHONUNBUFFERED=1 PYTHONPATH=$PWD/overlay WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID
for n in 8000 16000 32000; do for s in 0 1 2; do
  src=train/runs/stage1b.pdmx.n$n.s$s; [ -f $src/last.pt ] || { echo "missing $src"; continue; }
  d=/scratch/fs201276/rl41113/omr-runs/redecode.stage1b.n$n.s$s
  mkdir -p $d && ln -sf $PWD/$src/last.pt $d/last.pt && cp $src/manifest.json $d/manifest.json
  export OMR_SMT_HEIGHT=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('height',256)))" $d/manifest.json)
  grep -q "EXIT_CODE 0" $d/decode.log 2>/dev/null || { python train/predict_smt.py decode $d olimpic-scanned tuning > $d/decode.log 2>&1; echo "EXIT_CODE $?" >> $d/decode.log; }
  tail -1 $d/decode.log
done; done
