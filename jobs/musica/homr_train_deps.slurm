#!/bin/bash
# one-off CPU job: add pytorch_lightning 2.6.6 and segmentation_models_pytorch 0.6.0 (the versions of the artemis smoke-test venv) to the homr-train venv on Linz.
# Never install on the login node (24 GiB cap): this runs on a compute node. No torch change (uv resolves against what is installed; check the log for 'torch' lines).
#SBATCH -A p201276 -p zen4_0768 --qos idle_zen4_0768 -N 1 -t 00:30:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/homrdeps.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh
export UV_CACHE_DIR=$MUSICA_ROOT/uv-cache
V=$MUSICA_ROOT/venvs/homr-train
$V/bin/python -m pip freeze 2>/dev/null | grep -i -E "^(torch|torchvision|numpy|timm)==" > $MUSICA_ROOT/homr-train.before.txt || true
uv pip install --python $V/bin/python "pytorch_lightning==2.6.6" "segmentation_models_pytorch==0.6.0" "albumentations==2.0.8" "torchmetrics==1.9.0" 2>&1 | tail -15
$V/bin/python -m pip freeze 2>/dev/null | grep -i -E "^(torch|torchvision|numpy|timm)==" > $MUSICA_ROOT/homr-train.after.txt || true
diff $MUSICA_ROOT/homr-train.before.txt $MUSICA_ROOT/homr-train.after.txt && echo "torch/numpy/timm unchanged"
$V/bin/python -c "import pytorch_lightning, segmentation_models_pytorch; print('imports ok')"
