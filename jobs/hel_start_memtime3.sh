#!/bin/bash
# A3 timing runs, third try: the OOM at 94 GB was inside FlopCounterMode on the first steps (--flop-steps 0 turns it off). Run on hel: setsid nohup jobs/hel_start_memtime3.sh > /tmp/hel_start_memtime3.out 2>&1 < /dev/null &
cd /data/nfs/ruggsea/historical-omr
export OMR_ISSUE=34 OMR_PREREG=train/prereg/stage2_format_c.json HEL_STOP_UTC=05:50 HF_HOME=/data/nfs/ruggsea/hf-cache
M="--model Qwen/Qwen2.5-VL-7B-Instruct --recipe olimpic-synthetic-norm:1 --lines 8000 --seed 0 --steps 200 --batch 16 --issue 34 --group stage2-vlm-memtime --no-ckpt --no-wandb --flop-steps 0"
run() { name=$1; shift; d=train/runs/$name; mkdir -p $d; grep -q "EXIT_CODE 0" $d/train.log 2>/dev/null || jobs/hel_run.sh 0 $d/train.log .venv-gpu/bin/python train/train_vlm.py $M "$@" --out $d; }
run memtime3.hel.lora.mb4 --mode lora --micro-batch 4
run memtime3.hel.full.none.mb4 --mode full --master none --micro-batch 4 --mem-cap-gb 96
run memtime3.hel.lora.mb8 --mode lora --micro-batch 8
echo "$(date -u +%FT%TZ) memtime3 ALL_DONE" >> jobs/hel_memtime.log
