#!/bin/bash
# CPU job at MUSICA Linz (no login-node builds): venv $MUSICA_ROOT/venvs/omr-vlm for train_vlm.py (same pins as jobs/gsc1/vlm_requirements.txt)
# and the two 7B models in the site HF cache. Re-runnable. Read $MUSICA_ROOT/CACHE_COORDINATION.md before the download, write to it after.
#SBATCH -A p201276 -p zen4_0768 --qos idle_zen4_0768 -N 1 -t 02:00:00
#SBATCH -J omr-vlmvenv -o /scratch/fs201276/rl41113/omr-runs/logs/vlmvenv.%j.log
set -euxo pipefail
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh
V=$MUSICA_ROOT/venvs/omr-vlm
cd $MUSICA_ROOT/historical-omr
[ -x $V/bin/python ] || uv venv --python 3.12 $V
uv pip install --python $V/bin/python --index-strategy unsafe-best-match --extra-index-url https://download.pytorch.org/whl/cu130 -r jobs/gsc1/vlm_requirements.txt
$V/bin/python -c "import torch, transformers, peft; print(torch.__version__, transformers.__version__, peft.__version__)"
$V/bin/python - <<'P'
from huggingface_hub import HfApi, snapshot_download
api = HfApi()
for repo in ["Qwen/Qwen2.5-VL-7B-Instruct", "allenai/olmOCR-2-7B-1025"]:
    info = api.model_info(repo)
    print(repo, snapshot_download(repo, revision=info.sha, allow_patterns=["*.json", "*.safetensors", "*.txt", "*.jinja", "*.model"]))
P
echo BUILD_OK
