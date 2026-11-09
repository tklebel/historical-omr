#!/bin/bash
# D-2026-11-09-f rulings 2+3: rescore tuning-dev under the lenient LMX rule and the new harness hash. CPU only.
# Shadow run dirs data/runs/lenient/<name> hold copies of manifest/decode.log and symlinks to the existing decode text, so the
# original run dirs (and their pred/*.musicxml and score json) stay untouched. Results: data/eval/results/<model>.lenient/.
set -u
cd /data/nfs/ruggsea/historical-omr
mkdir -p data/runs/lenient
# name  source_run_dir  model_name  seed
while read -r name src model seed; do
  d=data/runs/lenient/$name
  mkdir -p $d/pred
  cp -n $src/manifest.json $src/decode.log $d/
  ln -sfn "$(readlink -f $src/pred/olimpic-scanned.tuning.jsonl)" $d/pred/olimpic-scanned.tuning.jsonl
  .venv/bin/python train/predict_smt.py score $d olimpic-scanned tuning $model $seed > $d/score.stdout 2>&1
  echo "$name EXIT $?"
done <<LIST
zeus data/runs/zeus-olimpic-1.0 zeus-olimpic-1.0.lenient 0
vlm.s0 data/runs/vlm.a3.lmx.s0.allbs4 vlm.a3.lmx.lenient 0
vlm.s1 data/runs/vlm.a3.lmx.s1 vlm.a3.lmx.lenient 1
vlm.s2 data/runs/vlm.a3.lmx.s2 vlm.a3.lmx.lenient 2
smt.s0 train/runs/format2.olimpic8k.lmx.s0 format2.olimpic8k.lmx.lenient 0
smt.s1 train/runs/format2.olimpic8k.lmx.s1 format2.olimpic8k.lmx.lenient 1
smt.s2 train/runs/format2.olimpic8k.lmx.s2 format2.olimpic8k.lmx.lenient 2
smt.s3 train/runs/format2.olimpic8k.lmx.s3 format2.olimpic8k.lmx.lenient 3
smt.s4 train/runs/format2.olimpic8k.lmx.s4 format2.olimpic8k.lmx.lenient 4
LIST
