#!/bin/bash
# CPU job: install the packages SMT needs that the shared MUSICA venv lacks into a per-project overlay
# (PYTHONPATH, never into the shared venv), then check them by running what training runs: the SMT augment() on an
# image and the SMT model import (an import of skimage alone missed its lazy scipy import, jobs 158904-6).
#SBATCH -A p201276 -p zen4_0768 --qos idle_zen4_0768 -N 1 -t 00:30:00
#SBATCH -J omr-overlay -o /scratch/fs201276/rl41113/omr-runs/logs/overlay.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
cd /data/fs201045/rl41113/historical-omr
O=$PWD/overlay
uv pip install --target $O --no-deps transformers==4.49.0 tokenizers==0.21.4 huggingface-hub==0.36.2 \
  scikit-image==0.25.2 imageio tifffile lazy-loader networkx "scipy>=1.14,<1.17" || exit 1
PYTHONPATH=$O python - <<'PY'
import sys, numpy as np, torch
sys.path.insert(0, "data/raw/git/smt")
import transformers
from data_augmentation.data_augmentation import augment
from smt_model import SMTConfig, SMTModelForCausalLM
for seed in range(20):
    np.random.seed(seed); torch.manual_seed(seed)
    x = augment((np.random.rand(256, 900) * 255).astype(np.uint8))
print("OVERLAY OK", transformers.__version__, tuple(x.shape))
PY
rc=$?; echo EXIT_CODE $rc; exit $rc   # afterok must see a failed check (job 158914 exited 0 after one)
