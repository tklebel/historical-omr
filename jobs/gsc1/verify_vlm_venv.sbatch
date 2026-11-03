#!/bin/bash
# Short GPU job on GSC1: the vlm-venv imports and torch sees an H200; also imports the SMT code train_vlm.py needs and a bf16 matmul.
# usage (on gsc1): sbatch jobs/gsc1/verify_vlm_venv.sbatch
#SBATCH -p idealab_cs2 -A idealab_cs2 --gres=gpu:h200.140gb:1 -t 00:10:00 -J omr_vlm_verify --cpus-per-task=4 --mem=32G
#SBATCH -o /cl_tmp/lazzaron/historical-omr/jobs/vlm_verify.%j.log
source /cl_tmp/lazzaron/vlm-venv/bin/activate
cd /cl_tmp/lazzaron/historical-omr
export PYTHONPATH=$PWD/overlay HF_HOME=/cl_tmp/lazzaron/hf-cache
nvidia-smi -L
python - <<'P'
import torch, transformers, peft, sys
print(torch.__version__, transformers.__version__, peft.__version__, "cuda", torch.version.cuda, "avail", torch.cuda.is_available())
print(torch.cuda.get_device_name(0), torch.cuda.get_device_properties(0).total_memory / 2**30, "GiB")
x = torch.randn(4096, 4096, device="cuda", dtype=torch.bfloat16); print("bf16 matmul ok", float((x @ x).float().abs().mean()) > 0)
sys.path.insert(0, "train"); import train_smt  # imports cv2, SMT repo, tracking, degrade
import train_vlm
print("train_vlm import ok; transformers file", transformers.__file__)
from transformers import Qwen2_5_VLForConditionalGeneration
print("VERIFY_OK")
P
