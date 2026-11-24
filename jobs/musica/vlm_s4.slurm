#!/bin/bash
# S4 of the plan to beat homr (issue #42): Qwen2.5-VL-7B LoRA, LMX, 2,000 steps, start 0, lines at height 512 (OMR_SMT_HEIGHT=512; the 7B imports the same loader as SMT). Same flags as vlm_cell_seed.slurm.
# 11-24 16:04Z: the first try (221593, micro-batch 2) ran out of memory at step ~60 (peak 82 GiB, 52-60 s per step). Now micro-batch 1 = 16 forward/backward per optimizer step of the SAME 16 lines (the loader yields the same lines and augmentation draws; the loss is a token mean over the step), the only change against the pre-registered arm (Manager ruling 11-24: option 2). 2,000 steps at about 55 s = about 30 h: two 24 h windows; the second is the same script (resumes from last.pt and opt files in $dir), queued afterany.
# EARLY STOP rule (written before the job): mean of the seconds-per-step values logged at steps 30,40,50,60 (each over the last 10 steps, so steps 21-60) above 70 s, or any logged peak above 88 GiB: the job kills its own python (PID in this script), writes EARLY_STOP to train.log and exits 2; no more hours are spent until the Manager is told.
# usage: sbatch -J beat1-vlm512 jobs/musica/vlm_s4.slurm ; the submitter runs ops/gpu_gate.py 42 train/prereg/beat_homr_roundA.json first (A07).
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 24:00:00
#SBATCH -o /data/fs201045/rl41113/historical-omr/jobs/musica/vlmcell.%j.log
source ~/musica-env.sh
cd $MUSICA_ROOT/historical-omr
source $MUSICA_ROOT/venvs/omr-vlm/bin/activate
export PYTHONUNBUFFERED=1 WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID OMR_ATTN=eager OMR_SMT_HEIGHT=512 PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
dir=/scratch/fs201045/rl41113/omr-runs/beat1.vlm512.s0; mkdir -p "$dir"
MODEL=Qwen/Qwen2.5-VL-7B-Instruct
grep -q "EARLY_STOP" "$dir/train.log" 2>/dev/null && { echo "EARLY_STOP is recorded in train.log: not restarting"; exit 2; }
if ! grep -q "EXIT_CODE 0" "$dir/train.log" 2>/dev/null; then
  python train/train_vlm.py --model $MODEL --recipe olimpic-synthetic-lmx:1 --target lmx --lines 8000 --seed 0 --steps 2000 --flop-steps 0 --micro-batch 1 --ckpt-every 250 --no-wandb --issue 42 --group beat1 --out "$dir" >> "$dir/train.log" 2>&1 &
  pid=$!
  save250="${dir}.save250"
  while kill -0 $pid 2>/dev/null; do
    sleep 30
    if [ -f "$dir/last.pt" ] && [ ! -f "$save250/last.pt.md5" ]; then   # the first save (step 250): copy out with md5 at both ends
      mkdir -p "$save250" && cp "$dir/last.pt" "$save250/last.pt" && cp "$dir/manifest.json" "$save250/manifest.json" && md5sum "$dir/last.pt" "$save250/last.pt" > "$save250/last.pt.md5"
    fi
    if [ ! -f "$dir/early_check.done" ] && grep -q "^step 60 loss" "$dir/train.log"; then
      touch "$dir/early_check.done"
      python - "$dir/train.log" <<'PY' || { kill $pid; wait $pid; echo "EARLY_STOP: step time (steps 21-60) or peak memory over the written limit" >> "$dir/train.log"; exit 2; }
import re, sys
rows = {int(m.group(1)): (float(m.group(2)), float(m.group(3))) for m in (re.match(r"step (\d+) loss \S+ gn \S+ ([\d.]+)s/step peak ([\d.]+) GiB", l) for l in open(sys.argv[1])) if m}
t = [rows[s][0] for s in (30, 40, 50, 60) if s in rows]; peak = max(v[1] for v in rows.values())
mean = sum(t) / len(t); print(f"early check: mean s/step over steps 21-60 = {mean:.1f}, peak {peak:.1f} GiB", flush=True)
sys.exit(1 if mean > 70 or peak > 88 else 0)
PY
    fi
  done
  wait $pid; echo "EXIT_CODE $?" >> "$dir/train.log"
fi
grep -q "EXIT_CODE 0" "$dir/train.log" || exit 1
grep -q "EXIT_CODE 0" "$dir/decode.log" 2>/dev/null || { python train/train_vlm.py decode "$dir" olimpic-scanned tuning --batch 4 >> "$dir/decode.log" 2>&1; echo "EXIT_CODE $?" >> "$dir/decode.log"; }
