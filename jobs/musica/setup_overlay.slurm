#!/bin/bash
# CPU job: install the packages SMT needs that the shared MUSICA venv lacks into a per-project overlay
# (PYTHONPATH, never into the shared venv), then import-check them. Same versions as hel's .venv-gpu.
#SBATCH -A p201276 -p zen4_0768 --qos idle_zen4_0768 -N 1 -t 00:30:00
#SBATCH -J omr-overlay -o /data/fs201045/rl41113/historical-omr/jobs/musica/overlay.%j.log
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
O=/data/fs201045/rl41113/historical-omr/overlay
uv pip install --target $O --no-deps transformers==4.49.0 tokenizers==0.21.4 huggingface-hub==0.36.2 \
  scikit-image==0.25.2 imageio tifffile lazy-loader networkx
PYTHONPATH=$O python -c "import transformers, tokenizers, huggingface_hub, skimage, cv2, torch, torchvision; print('OVERLAY OK', transformers.__version__, tokenizers.__version__, huggingface_hub.__version__, skimage.__version__, torch.__version__)"
echo EXIT_CODE $?
