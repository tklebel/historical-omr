#!/bin/bash
# HOMRCLEAN stage 1 CONTINUED to epoch 12 (Manager 11-27, D-2026-11-27-b): resumes from the newest checkpoint of stage 1 (same 35-epoch schedule); 6 epochs of homr's transformer on the clean index (data/homr_clean/index_final_vocabok_c.txt), then stop; resumable: submit twice, the second with --dependency=afterany:<first>.
# usage: sbatch -J homr-stage1 jobs/musica/homr_stage1.slurm   (pick-lane and ops/gpu_gate.py 42 first; not a pre-registered arm, a first look at a clean homr)
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 24:00:00
#SBATCH -o /data/fs201045/rl41113/historical-omr/jobs/musica/homrstage1c.%j.log
source ~/musica-env.sh
export PYTHONUNBUFFERED=1 UV_CACHE_DIR=$MUSICA_ROOT/uv-cache OMP_NUM_THREADS=2 HF_HOME=$MUSICA_ROOT/hf-cache-homr
V=$MUSICA_ROOT/venvs/homr-train
R=/scratch/fs201276/rl41113/omr-runs; mkdir -p $R
guard=$R/.space_guard.$SLURM_JOB_ID
dd if=/dev/zero of=$guard bs=1M count=5120 2>/dev/null; rc=$?; rm -f $guard
[ $rc -ne 0 ] && { echo "SCRATCH FULL: cannot write 5 GiB to $R (shared fileset); not starting."; exit 3; }
out=$R/homr_clean_stage1; mkdir -p $out
python3 -c "import json,sys;sys.exit(0 if json.load(open(sys.argv[1])).get('stop_step',0)>=93456 else 1)" $out/result.json 2>/dev/null && { echo "epoch 12 already reached (result.json stop_step 93456): nothing to do"; exit 0; }
D=$MUSICA_ROOT/historical-omr/data/homr_clean
[ -s $D/index_final_vocabok_c.txt ] || { echo "no $D/index_final_vocabok_c.txt"; exit 4; }
cd $D/train_src
$V/bin/python ../stage1/run_stage1.py ../index_final_vocabok_c.txt $out 12 20 >> $out/train.log 2>&1; echo "EXIT_CODE $?" >> $out/train.log
tail -3 $out/train.log | cut -c1-300
