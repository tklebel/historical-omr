#!/bin/bash
# DHinfra smoke test, 1 L40S, <= 75 min (1.40 of the 2 CT of a Test project). NOT RUN YET. Written 2026-11-24 from the console docs "Your first job"
# (lines copied) with the ADAPTED lines marked. Submit from /mnt/nfs/projects/<slug>/historical-omr:  sbatch ops/dhinfra/smoke.sbatch
# Before submitting, replace SLUG below (the project name shown in the console) and copy in: this repo (git archive, no data), data/raw/git/smt,
# data/datasets/scratch-v1c-train8000 with only the images its rows name, and the 50-line tuning-dev subset. No real-source lines. No uploads.
#SBATCH --job-name=omr-smoke
#SBATCH --partition=inference                 # ADAPTED (docs: compute)
#SBATCH --nodes=1
#SBATCH --ntasks-per-node=1
#SBATCH --gres=gpu:l40s:1                     # ADAPTED, gres string UNTESTED (docs: gpu:h200:1)
#SBATCH --cpus-per-task=4                     # ADAPTED (docs: 8)
#SBATCH --mem=32G                             # ADAPTED (docs: 64G)
#SBATCH --time=01:15:00                       # 1 + 4/60 + 32/600 = 1.12 CT/h -> 1.40 CT; must fit the remaining CT or the job pends (AssocGrpBillingMinutes)
#SBATCH --output=runs/slurm-%j.out
#SBATCH --error=runs/slurm-%j.err
set -euo pipefail
cd "${SLURM_SUBMIT_DIR}"
mkdir -p runs
SLUG=REPLACE_WITH_PROJECT_SLUG
ENV=/mnt/nfs/projects/${SLUG}/envs/shared
IMG=/mnt/nfs/software/containers/images/dhinfra-pytorch-26.04.sqsh

# 1. internet from a compute node (answers the open question; a failure here is information, not an error)
curl -sI https://huggingface.co | head -1 || echo "NO INTERNET from compute node"
nvidia-smi -L

# 2. venv on project storage, built and used only inside the PyTorch image (docs), reuses image torch; called by full path, not activated
srun --container-image=${IMG} --container-workdir="${SLURM_SUBMIT_DIR}" bash -c '
  set -euo pipefail
  [ -x '"${ENV}"'/bin/python ] || { uv venv --system-site-packages '"${ENV}"' && uv pip install --python '"${ENV}"'/bin/python -r ops/dhinfra/requirements-overlay.txt; }
  '"${ENV}"'/bin/python -c "import torch,transformers,cv2;print(torch.__version__, torch.cuda.get_device_name(0), transformers.__version__)"
  # 3. train 3,000 steps (ckpt every 500), then decode 50 lines (GPU step only; scoring is done on artemis)
  '"${ENV}"'/bin/python train/train_smt.py --recipe scratch-v1c-train8000:1 --lines 8000 --seed 0 --steps 3000 --ckpt-every 500 --batch 16 --target lmx --no-wandb --out train/runs/smoke-l40s
  DECODE_IDS=ops/dhinfra/smoke_ids_50.txt '"${ENV}"'/bin/python train/predict_smt.py decode train/runs/smoke-l40s olimpic-scanned tuning
'
# no --container-mounts: home, /mnt/nfs/projects (write), /mnt/nfs/datasets, /mnt/nfs/models and the GPU are visible (docs)
