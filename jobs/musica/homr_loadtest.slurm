#!/bin/bash
# T205 loader test (Manager approved 11-25): same 300 optimizer steps as the slice (backbone frozen, 32 samples per step), but the 19,990 slice images and token files are copied to /scratch/fs201276 first,
# to see whether the data loader wait (1.6-1.9 s of a 2.2-2.55 s step on /data) goes away. Run directory on /scratch/fs201276. Not a pre-registered arm: a cost measurement (gate: issue 42, as the slice).
# usage: sbatch -J homr-loadtest jobs/musica/homr_loadtest.slurm
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 01:30:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/homrloadtest.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh
export PYTHONUNBUFFERED=1 UV_CACHE_DIR=$MUSICA_ROOT/uv-cache OMP_NUM_THREADS=4 HF_HOME=$MUSICA_ROOT/hf-cache-homr
V=$MUSICA_ROOT/venvs/homr-train
R=/scratch/fs201276/rl41113/omr-runs; mkdir -p $R
guard=$R/.space_guard.$SLURM_JOB_ID
dd if=/dev/zero of=$guard bs=1M count=3072 2>/dev/null; rc=$?; rm -f $guard
[ $rc -ne 0 ] && { echo "SCRATCH FULL: cannot write 3 GiB to $R; not starting."; exit 3; }
D=$MUSICA_ROOT/historical-omr/data/homr_clean; W=/scratch/fs201276/rl41113/homr_loadtest; out=$R/homr_loadtest.$SLURM_JOB_ID; mkdir -p $W $out
# own copy of the homr source (1.4 MB) with a real converted/ folder holding only the slice files
rsync -a --exclude converted $D/train_src/ $W/train_src/; mkdir -p $W/train_src/converted $W/slice
cp $D/slice/run_slice.py $D/slice/index.txt $W/slice/
tr ',' '\n' < $D/slice/index.txt | sed 's#^converted/##' | sort -u > $W/files_from.txt
t0=$(date +%s); rsync -a --files-from=$W/files_from.txt $D/converted/ $W/train_src/converted/ || { echo COPY_FAILED; exit 4; }
echo "copied $(wc -l < $W/files_from.txt) files in $(( $(date +%s) - t0 )) s; $(du -sh $W/train_src/converted | cut -f1)"
cd $W/train_src
$V/bin/python ../slice/run_slice.py ../slice/index.txt $out 300 500 258900 > $out/train.log 2>&1; echo "EXIT_CODE $?" >> $out/train.log
cp $out/train.log $D/slice/loadtest_train.log 2>/dev/null; tail -3 $out/train.log | cut -c1-300
