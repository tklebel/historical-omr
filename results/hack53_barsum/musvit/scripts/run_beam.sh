#!/bin/bash
# beam 8 n-best, 8 shards in parallel per (start, set), one (start, set) after another
cd /data/nfs/tims/historical-omr-errors/ceil_h53_musvit
export HF_HOME=/data/nfs/tims/.cache/huggingface CUDA_VISIBLE_DEVICES=${GPU:-0}
P=env/venv/bin/python
for s in s0 s1; do for set in tuning smb; do
  [ -f out/beam8.$s.$set.done ] && continue
  for i in 0 1 2 3 4 5 6 7; do
    $P scripts/decode_musvit.py ckpt/musvit40k.ft.$s $set beam 8 $i 8 out/beam8.$s.$set.sh$i.jsonl > logs/beam8.$s.$set.sh$i.log 2>&1 &
  done
  wait
  ok=1; for i in 0 1 2 3 4 5 6 7; do grep -q DONE logs/beam8.$s.$set.sh$i.log || ok=0; done
  [ $ok = 1 ] && cat out/beam8.$s.$set.sh?.jsonl > out/beam8.$s.$set.jsonl && touch out/beam8.$s.$set.done
done; done
echo ALLDONE >> logs/beam.status
