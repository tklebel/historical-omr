#!/bin/bash
#SBATCH --account p201276
#SBATCH --qos idle_zen4_0768_h100x4
#SBATCH -p zen4_0768_h100x4
#SBATCH --gres=gpu:1 -t 04:00:00
#SBATCH -J pagecls-pilot-v2
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
D=$MUSICA_ROOT/pagecls; cd $D
vllm serve Qwen/Qwen3-VL-8B-Instruct --served-model-name vlm --port 8000 --max-model-len 8192 --limit-mm-per-prompt '{"image":1}' --mm-processor-kwargs '{"max_pixels": 1048576}' > vllm.log 2>&1 &
SP=$!
for i in $(seq 120); do curl -sf localhost:8000/v1/models >/dev/null && break; kill -0 $SP || { echo server died; exit 1; }; sleep 15; done
curl -sf localhost:8000/v1/models >/dev/null || { echo not ready; exit 1; }
for s in 1 2; do timeout 1800 python label_pages.py manifest.jsonl out.v2.s$s.jsonl $s 0.3 v2 || { echo EXIT_CODE $? seed $s; kill $SP; exit 1; }; done
echo EXIT_CODE 0; kill $SP
