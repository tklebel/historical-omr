#!/bin/bash
# CPU job on GSC1 (no login-node builds): create /cl_tmp/lazzaron/vlm-venv for jobs/gsc1/vlm_train.sbatch. Re-runnable (skips if torch already imports).
# usage (on gsc1): sbatch jobs/gsc1/build_vlm_venv.sbatch
#SBATCH -p idealab_cs2 -A idealab_cs2 -t 01:00:00 -J omr_vlm_venv --cpus-per-task=8 --mem=32G
#SBATCH -o /cl_tmp/lazzaron/historical-omr/jobs/vlm_venv.%j.log
set -euxo pipefail
export PATH=$HOME/.local/bin:$PATH UV_CACHE_DIR=/cl_tmp/lazzaron/uv-cache TMPDIR=/cl_tmp/lazzaron/tmp
V=/cl_tmp/lazzaron/vlm-venv
[ -x $V/bin/python ] || uv venv --python 3.12 $V
# unsafe-best-match: torch==2.11.0+cu130 exists only on the pytorch index, PyPI is listed first and would hide it under the default first-index rule
uv pip install --python $V/bin/python --index-strategy unsafe-best-match --extra-index-url https://download.pytorch.org/whl/cu130 -r /cl_tmp/lazzaron/historical-omr/jobs/gsc1/vlm_requirements.txt
$V/bin/python -c "import torch, transformers, peft; print(torch.__version__, transformers.__version__, peft.__version__, torch.version.cuda)"
echo BUILD_OK
