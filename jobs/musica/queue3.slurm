#!/bin/bash
# GPU job: work through a stage-1 queue file on one H100 (same steps as jobs/hel_queue.sh: train, then decode
# tuning-dev; a run whose logs end in EXIT_CODE 0 is skipped, train_smt resumes from last.pt, so a preempted idle job
# is simply resubmitted). A run whose log stops growing for 15 min is killed (stall) and the job exits non-zero.
# usage (queue3: run directories under /scratch/fs201276): sbatch jobs/musica/queue3.slurm <queue file>
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 04:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/queue.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
cd /data/fs201045/rl41113/historical-omr
export PYTHONUNBUFFERED=1 PYTHONPATH=$PWD/overlay WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID
# 11-25: scratch can fill up (shared fileset, 'No space left on device' killed S3). Prove 1 GiB of headroom for checkpoints before any run starts; stop early with a clear message.
RUNS=/scratch/fs201276/rl41113/omr-runs   # 11-25: moved off the full /scratch/fs201045 (Manager); fileset fs201276 shared with persona-sweep (floor 70 GB)
mkdir -p $RUNS
guard=$RUNS/.space_guard.$SLURM_JOB_ID
dd if=/dev/zero of=$guard bs=1M count=1024 2>/dev/null; rc=$?; rm -f $guard
[ $rc -ne 0 ] && { echo "SCRATCH FULL: cannot write 1 GiB to /scratch/fs201276/rl41113/omr-runs (shared fileset quota); not starting. Ask the Manager to free space."; exit 3; }
step() {   # step <log> <command...>: run, kill on a 15-min stall, log EXIT_CODE
  log=$1; shift
  touch "$log"   # the stall clock starts now, not at the last write of an earlier attempt
  "$@" >> "$log" 2>&1 & pid=$!
  while kill -0 $pid 2>/dev/null; do
    sleep 60
    last=$(stat -c %Y "$log" "$(dirname "$log")/metrics.jsonl" 2>/dev/null | sort -n | tail -1); [ $(( $(date +%s) - last )) -gt 900 ] && { echo "STALL: no log output for 900 s" >> "$log"; kill $pid; }
  done
  wait $pid; rc=$?; echo "EXIT_CODE $rc" >> "$log"; return $rc
}
while read -r name args; do
  [ -z "$name" ] && continue
  dir=$RUNS/$name; mkdir -p "$dir"   # 11-07 Manager: checkpoints on /scratch until the fileset floor is set
  [ -f "$dir/manifest.json" ] && export OMR_SMT_HEIGHT=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('height',256)))" "$dir/manifest.json")   # a resume trains at the manifest height too (11-25: S2 resumed at 256 after 186,000 steps at 384)
  grep -q "EXIT_CODE 0" "$dir/train.log" 2>/dev/null || step "$dir/train.log" python train/train_smt.py $args --out "$dir" || exit 1
  [ -f "$dir/manifest.json" ] && export OMR_SMT_HEIGHT=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('height',256)))" "$dir/manifest.json")   # decode height = manifest height (D-2026-11-24-ah; the guard refuses a mismatch)
  grep -q "EXIT_CODE 0" "$dir/decode.log" 2>/dev/null || step "$dir/decode.log" python train/predict_smt.py decode "$dir" olimpic-scanned tuning || exit 1
  echo "$(date -u +%FT%TZ) $name done"
done < "$1"
echo "$(date -u +%FT%TZ) queue end"
