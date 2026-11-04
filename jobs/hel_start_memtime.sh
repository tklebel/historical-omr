#!/bin/bash
# A3 (Qwen2.5-VL-7B) 200-step memory/timing runs on hel card 0 after the format2 queue ends and the 7B weights are on NFS (issue #34, plan row A3).
# Variants (one 96 GB Blackwell card; full+fp32 master needs ~112 GB static so it is not tried here): lora mb4, lora mb8, full master none mb4.
# Run on hel: setsid nohup jobs/hel_start_memtime.sh > /tmp/hel_start_memtime.out 2>&1 < /dev/null &
cd /data/nfs/ruggsea/historical-omr
export OMR_ISSUE=34 OMR_PREREG=train/prereg/stage2_format_c.json HEL_STOP_UTC=05:50 HF_HOME=/data/nfs/ruggsea/hf-cache
in_window() { h=$(TZ=Europe/Vienna date +%H%M); [ "$((10#$h))" -ge 2000 ] || [ "$((10#$h))" -lt 750 ]; }
free_card() { [ "$(nvidia-smi -i 0 --query-gpu=memory.used --format=csv,noheader,nounits)" -lt 300 ]; }
until grep -q ALL_DONE data/logs/pull_7b_1104.log 2>/dev/null; do sleep 120; done
until tail -1 jobs/hel_queue.0.log | grep -q "queue end" && [ "$(tail -1 jobs/hel_queue.0.log | cut -c1-16)" \> "2026-11-04T02" ]; do sleep 120; done
until in_window && free_card; do sleep 60; done
M="--model Qwen/Qwen2.5-VL-7B-Instruct --recipe olimpic-synthetic-norm:1 --lines 8000 --seed 0 --steps 200 --batch 16 --issue 34 --group stage2-vlm-memtime --no-ckpt --no-wandb"
run() { name=$1; shift; d=train/runs/$name; mkdir -p $d; grep -q "EXIT_CODE 0" $d/train.log 2>/dev/null || jobs/hel_run.sh 0 $d/train.log .venv-gpu/bin/python train/train_vlm.py $M "$@" --out $d; }
run memtime.hel.lora.mb4 --mode lora --micro-batch 4
run memtime.hel.lora.mb8 --mode lora --micro-batch 8
run memtime.hel.full.none.mb4 --mode full --master none --micro-batch 4 --mem-cap-gb 96
echo "$(date -u +%FT%TZ) memtime ALL_DONE" >> jobs/hel_memtime.log
