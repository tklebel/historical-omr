#!/bin/bash
# A3 200-step timing runs, second try (first try 11-04 02:49Z: LoRA mb4 and mb8 ran out of memory at 94 GB; --mem-cap-gb 96 gave a fraction above 1, fixed): smaller micro batches. Run on hel: setsid nohup jobs/hel_start_memtime2.sh > /tmp/hel_start_memtime2.out 2>&1 < /dev/null &
cd /data/nfs/ruggsea/historical-omr
export OMR_ISSUE=34 OMR_PREREG=train/prereg/stage2_format_c.json HEL_STOP_UTC=05:50 HF_HOME=/data/nfs/ruggsea/hf-cache
free_card() { [ "$(nvidia-smi -i 0 --query-gpu=memory.used --format=csv,noheader,nounits)" -lt 300 ]; }
until free_card; do sleep 30; done
M="--model Qwen/Qwen2.5-VL-7B-Instruct --recipe olimpic-synthetic-norm:1 --lines 8000 --seed 0 --steps 200 --batch 16 --issue 34 --group stage2-vlm-memtime --no-ckpt --no-wandb"
run() { name=$1; shift; d=train/runs/$name; mkdir -p $d; grep -q "EXIT_CODE 0" $d/train.log 2>/dev/null || jobs/hel_run.sh 0 $d/train.log .venv-gpu/bin/python train/train_vlm.py $M "$@" --out $d; }
run memtime.hel.lora.mb2 --mode lora --micro-batch 2
run memtime.hel.lora.mb1 --mode lora --micro-batch 1
run memtime.hel.full.none.mb1 --mode full --master none --micro-batch 1 --mem-cap-gb 96
echo "$(date -u +%FT%TZ) memtime2 ALL_DONE" >> jobs/hel_memtime.log
