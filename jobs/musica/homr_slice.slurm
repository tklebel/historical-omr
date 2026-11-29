#!/bin/bash
# T205 HOMRSLICE: time 800 optimizer steps (500 frozen backbone + 300 unfrozen) of homr's TrOMR transformer on data/homr_clean/slice/index.txt, 1 H100.
# The venv homr-train is built here (compute node, internet), never on the login node. Not a pre-registered arm: a cost measurement; ops/gpu_gate.py 42 train/prereg/beat_homr_roundA.json printed ok.
# usage: sbatch -J homr-slice jobs/musica/homr_slice.slurm
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 02:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/logs/homrslice.%j.log
export PYTHONDONTWRITEBYTECODE=1 TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp; mkdir -p $TMPDIR
source ~/musica-env.sh
export PYTHONUNBUFFERED=1 UV_CACHE_DIR=$MUSICA_ROOT/uv-cache OMP_NUM_THREADS=4 HF_HOME=$MUSICA_ROOT/hf-cache-homr
V=$MUSICA_ROOT/venvs/homr-train
if ! $V/bin/python -c "import torch, transformers, x_transformers, timm, albumentations, augraphy, onnxruntime, rapidocr" 2>/dev/null; then
  rm -rf $V; uv venv -q $V --python 3.12
  cat > $V.req.txt <<'R'
torch>=2.7.1,<2.15
transformers>=4.53.2,<5
accelerate
timm
x-transformers>=2.16.1,<2.31.19
safetensors
albumentations>=2.0.8,<3
augraphy>=8.2.6,<9
opencv-python-headless>=4.13.0.92
Pillow>=12.1.1
numpy>=2.4.2,<3
onnxruntime>=1.24.1,<2
rapidocr>=3.7.0,<4
requests
pypdfium2>=4,<6
R
  uv pip install -q --python $V/bin/python -r $V.req.txt || { echo "VENV_BUILD_FAILED"; exit 3; }
fi
$V/bin/python -m pip --version >/dev/null 2>&1; uv pip freeze --python $V/bin/python | grep -i -E "^(torch|transformers|accelerate|timm|x-transformers|albumentations|augraphy|numpy|opencv|onnxruntime|rapidocr)=="
nvidia-smi --query-gpu=name,memory.total --format=csv; which gcc; nproc
D=$MUSICA_ROOT/historical-omr/data/homr_clean; out=/scratch/fs201045/rl41113/omr-runs/homr_slice.$SLURM_JOB_ID; mkdir -p $out
cd $D/train_src
$V/bin/python ../slice/run_slice.py ../slice/index.txt $out 800 500 258900 > $out/train.log 2>&1; echo "EXIT_CODE $?" >> $out/train.log
cp $out/train.log $out/result.json $D/slice/ 2>/dev/null; tail -5 $out/train.log
