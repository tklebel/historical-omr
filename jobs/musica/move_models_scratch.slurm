#!/bin/bash
# CPU job: move the two VLM base models from the /data fileset to /scratch, leave symlinks (Linz fileset floor, manager 11-07). rsync first, delete only after a size match.
#SBATCH -A p201276 -p zen4_0768 --qos idle_zen4_0768 -N 1 -t 02:00:00
#SBATCH -o /data/fs201045/rl41113/historical-omr/jobs/musica/move_models.%j.log
set -e
H=/data/fs201045/rl41113/hf-cache; S=/scratch/fs201045/rl41113/hf-cache-omr; mkdir -p $S
for m in models--Qwen--Qwen2.5-VL-7B-Instruct models--allenai--olmOCR-2-7B-1025; do
  [ -L $H/$m ] && { echo "$m already a link"; continue; }
  rsync -a $H/$m/ $S/$m/
  a=$(du -sb $H/$m | cut -f1); b=$(du -sb $S/$m | cut -f1); echo "$m data=$a scratch=$b"
  [ "$a" = "$b" ] || { echo SIZE MISMATCH; exit 1; }
  rm -rf $H/$m && ln -s $S/$m $H/$m
done
du -sb $H/models--Qwen--Qwen2.5-VL-7B-Instruct/ $H/models--allenai--olmOCR-2-7B-1025/ ; echo move done
