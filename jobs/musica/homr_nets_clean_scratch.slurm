#!/bin/bash
# HOMRNETS (Manager 11-27): retrain homr's segmentation net (segnet) and its two staff-relation nets (vertical staff_relations_pdmx2, horizontal staff_pieces_h1) on clean data only.
# One script, two submissions, because the relation pairs are cut from the OUTPUT of the clean segnet (inputs of the relation nets are segnet maps):
#   1) sbatch --export=ALL,STAGE=segnet    jobs/musica/homr_nets_clean.slurm   -> $R/homr_nets_clean/segnet/segnet_clean.pth   (then on artemis: export_nets.py segnet, build the pairs, rsync them, see homr_nets_clean_rsync.txt)
#   2) sbatch --export=ALL,STAGE=relations jobs/musica/homr_nets_clean.slurm   -> $R/homr_nets_clean/{vertical,horizontal}/*.pth + *.onnx
# Each net saves its weights separately and is skipped if its final file exists. Segnet resumes from the newest Lightning checkpoint (rerun the same command, or --dependency=afterany:<id>);
# the relation nets take minutes and restart from epoch 0 if killed. 1 GPU, idle QoS: pick-lane and ops/gpu_gate.py first (as homr_stage1c.slurm). Not a pre-registered arm.
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 24:00:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/homrnets.%j.log
source ~/musica-env.sh
# 2026-11-28: the Linz fileset fs201045 is at its quota; everything this job writes goes to scratch (musica-env.sh sets XDG_CACHE_HOME to fs201045, so it is reset here, after the source)
mkdir -p /scratch/fs201276/rl41113/omr-runs/tmp-nets /scratch/fs201276/rl41113/omr-runs/xdg-nets /scratch/fs201276/rl41113/omr-runs/inductor-nets
export TMPDIR=/scratch/fs201276/rl41113/omr-runs/tmp-nets XDG_CACHE_HOME=/scratch/fs201276/rl41113/omr-runs/xdg-nets TORCHINDUCTOR_CACHE_DIR=/scratch/fs201276/rl41113/omr-runs/inductor-nets PYTHONDONTWRITEBYTECODE=1 WANDB_MODE=disabled
export PYTHONUNBUFFERED=1 UV_CACHE_DIR=$MUSICA_ROOT/uv-cache OMP_NUM_THREADS=4 TORCH_HOME=$MUSICA_ROOT/torch-cache NO_ALBUMENTATIONS_UPDATE=1
STAGE=${STAGE:-segnet}
V=$MUSICA_ROOT/venvs/homr-train
R=/scratch/fs201276/rl41113/omr-runs; mkdir -p $R
guard=$R/.space_guard.$SLURM_JOB_ID
dd if=/dev/zero of=$guard bs=1M count=5120 2>/dev/null; rc=$?; rm -f $guard
[ $rc -ne 0 ] && { echo "SCRATCH FULL: cannot write 5 GiB to $R (shared fileset); not starting."; exit 3; }
out=$R/homr_nets_clean; mkdir -p $out
D=$MUSICA_ROOT/historical-omr/data/homr_clean
cd $D/train_src          # every path below is resolved from here, like homr's loaders do
$V/bin/python -c "import pytorch_lightning, segmentation_models_pytorch" 2>/dev/null || [ "$STAGE" != segnet ] || { echo "venv $V lacks pytorch_lightning / segmentation_models_pytorch: install them first (uv pip install --python $V/bin/python pytorch-lightning segmentation-models-pytorch)"; exit 5; }
if [ "$STAGE" = segnet ]; then
  [ -d $D/nets/data/segdata/images ] || { echo "no $D/nets/data/segdata (rsync it first)"; exit 4; }
  [ -s $TORCH_HOME/hub/checkpoints/resnet18-f37072fd.pth ] || { echo "no resnet18 ImageNet start weights in $TORCH_HOME/hub/checkpoints (copy from artemis nets/torch_cache)"; exit 4; }
  $V/bin/python $D/nets/train_segnet_clean.py $D/nets/data/segdata $out/segnet 3 8 >> $out/segnet.log 2>&1; echo "EXIT_CODE $?" >> $out/segnet.log
  tail -3 $out/segnet.log | cut -c1-300
else
  P=$D/nets/pkg; REL=$D/nets/data/rel
  [ -d $REL/staff_relations/pairs ] || { echo "no $REL/staff_relations/pairs (rsync the pair sets first)"; exit 4; }
  export PYTHONPATH=$D/train_src:$P          # homr + training from train_src, validation from nets/pkg
  dirs=$(ls -d $REL/*/ | tr '\n' ' ')
  [ -s $out/vertical/staff_relations_clean.pth ] || $V/bin/python -m training.staff_relations.train --kind vertical --epochs 5 --directories $dirs --cache $out/cache_vertical --output $out/vertical/staff_relations_clean.onnx >> $out/vertical.log 2>&1
  [ -s $out/horizontal/staff_pieces_clean.pth ] || $V/bin/python -m training.staff_relations.train --kind horizontal --directories $REL/staff_relations --cache $out/cache_horizontal --output $out/horizontal/staff_pieces_clean.onnx >> $out/horizontal.log 2>&1
  tail -n 3 $out/vertical.log $out/horizontal.log | cut -c1-300
  # --- check_out begin (2026-11-29: the job used to end 0 when a net failed, because the last command was tail)
  check_out() { local miss=0 f; for f in vertical/staff_relations_clean.pth vertical/staff_relations_clean.onnx horizontal/staff_pieces_clean.pth horizontal/staff_pieces_clean.onnx; do [ -s "$1/$f" ] || { echo "MISSING $1/$f"; miss=1; }; done; return $miss; }
  # --- check_out end
  check_out $out || { echo "RELATION NETS FAILED: outputs missing (2 .pth and 2 .onnx expected; export from a .pth: data/homr_clean/stage1/export_nets.py on a host with onnx)"; exit 5; }
fi
