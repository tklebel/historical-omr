#!/bin/bash
# GPU job: decode the kept weights (step_<N>.pt) of the six hero runs, so the learning curves keep coming when artemis cannot be reached.
# Every 10 min: for each hero run, newest step first, one checkpoint at a time: if <run>/curve/step_<N>/decode.<set>.log does not end in EXIT_CODE 0,
# decode olimpic-scanned, smb-dev2 and olimpic-drawn (tuning) into <run>/curve/step_<N>/pred/ (last.pt there is a symlink to ../../step_<N>.pt).
# Scoring happens on artemis CPU from the pulled pred folders. Chain it: sbatch curve_decode.slurm, then --dependency=afterany:<id> twice.
# A decode whose log stops growing for 15 min is killed (stall); a step file younger than 3 min (still being written) is skipped.
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 16:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/curve.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
RUNS=/scratch/fs201276/rl41113/omr-runs
cd $RUNS/evalroot   # code copy of the pinned tree with the smb-dev2 and olimpic-drawn manifests (see decode_sets.slurm)
export PYTHONUNBUFFERED=1 PYTHONPATH=/data/fs201045/rl41113/historical-omr/overlay WANDB_MODE=disabled OMR_JOB=lnz-curve-$SLURM_JOB_ID
HEROES=${HEROES:-"hero1.musvitplus.s0 hero1.musvitplus.s1 hero1.musvitplus.s2 hero1.musvitlmx.s0 hero1.musvitwide.s0 hero1.musvitcombo.s0"}   # override: sbatch --export=ALL,HEROES="run1 run2" (a second chain for later hero starts, e.g. hero1.mix25.s0 hero1.mix50.s0)
SETS="olimpic-scanned smb-dev2 olimpic-drawn"
step() {   # step <log> <command...>: run, kill on a 15-min stall, log EXIT_CODE
  log=$1; shift
  touch "$log"
  "$@" >> "$log" 2>&1 & pid=$!
  while kill -0 $pid 2>/dev/null; do
    sleep 60
    last=$(stat -c %Y "$log" 2>/dev/null); [ $(( $(date +%s) - last )) -gt 900 ] && { echo "STALL: no log output for 900 s" >> "$log"; kill $pid; }
  done
  wait $pid; rc=$?; echo "EXIT_CODE $rc" >> "$log"; return $rc
}
done_ok() { [ "$(grep '^EXIT_CODE' "$1" 2>/dev/null | tail -1)" = "EXIT_CODE 0" ]; }
while true; do
  for run in $HEROES; do
    r=$RUNS/$run; [ -d "$r" ] || continue
    for f in $(ls $r/step_*.pt 2>/dev/null | sort -t_ -k2 -n -r); do
      [ $(( $(date +%s) - $(stat -c %Y "$f") )) -lt 180 ] && continue
      n=$(basename "$f" .pt); d=$r/curve/$n
      todo=""; for s in $SETS; do done_ok "$d/decode.$s.log" || todo="$todo $s"; done
      [ -z "$todo" ] && continue
      mkdir -p "$d"; ln -sfn "../../$n.pt" "$d/last.pt"; cp -f "$r/manifest.json" "$d/manifest.json"
      export OMR_SMT_HEIGHT=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('height',256)))" "$d/manifest.json")
      for s in $todo; do
        step "$d/decode.$s.log" python train/predict_smt.py decode "$d" $s tuning
        echo "$(date -u +%FT%TZ) $run $n $s $(tail -1 $d/decode.$s.log)"
      done
    done
  done
  sleep 600
done
