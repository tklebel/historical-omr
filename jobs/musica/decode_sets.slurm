#!/bin/bash
# GPU job: decode finished runs on extra eval sets (tuning tier) on one idle H100. Run folders are under /scratch/fs201276/rl41113/omr-runs.
# A set whose decode.<set>.log already ends in EXIT_CODE 0 is skipped (predict_smt resumes from pred/<set>.tuning.jsonl, so a preempted job is simply resubmitted).
# A decode whose log stops growing for 15 min is killed (stall).
# The manifests for smb-dev2 and olimpic-drawn live in the code copy evalroot (the fs201045 fileset was over quota on 11-30), not in the pinned tree:
# evalroot = the pinned tree (9bd83692) minus data/, with data/* symlinked back and the two manifests (image paths under evalroot/images) added.
# usage: sbatch jobs/musica/decode_sets.slurm <run name> <set1,set2,...>
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 02:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/decode.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
RUNS=/scratch/fs201276/rl41113/omr-runs
cd $RUNS/evalroot
export PYTHONUNBUFFERED=1 PYTHONPATH=/data/fs201045/rl41113/historical-omr/overlay WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID
name=$1; sets=${2//,/ }; dir=$RUNS/$name
[ -f "$dir/last.pt" ] || { echo "no $dir/last.pt"; exit 2; }
step() {   # step <log> <command...>: run, kill on a 15-min stall, log EXIT_CODE
  log=$1; shift
  touch "$log"
  "$@" >> "$log" 2>&1 & pid=$!
  while kill -0 $pid 2>/dev/null; do
    sleep 60
    last=$(stat -c %Y "$log" 2>/dev/null | sort -n | tail -1); [ $(( $(date +%s) - last )) -gt 900 ] && { echo "STALL: no log output for 900 s" >> "$log"; kill $pid; }
  done
  wait $pid; rc=$?; echo "EXIT_CODE $rc" >> "$log"; return $rc
}
[ -f "$dir/manifest.json" ] && export OMR_SMT_HEIGHT=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('height',256)))" "$dir/manifest.json")   # decode height = manifest height
rc_all=0
for set in $sets; do
  last=$(grep "^EXIT_CODE" "$dir/decode.$set.log" 2>/dev/null | tail -1)
  [ "$last" = "EXIT_CODE 0" ] && { echo "$name $set already done"; continue; }
  step "$dir/decode.$set.log" python train/predict_smt.py decode "$dir" $set tuning || rc_all=1
  echo "$(date -u +%FT%TZ) $name $set done rc=$rc_all"
done
exit $rc_all
