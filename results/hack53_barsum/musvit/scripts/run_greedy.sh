#!/bin/bash
# greedy reproduction (batch 48 exactly as predict_smt) then greedy one line per batch; both starts, both sets
cd /data/nfs/tims/historical-omr-errors/ceil_h53_musvit
export HF_HOME=/data/nfs/tims/.cache/huggingface CUDA_VISIBLE_DEVICES=${GPU:-0}
P=env/venv/bin/python
for mode in greedy greedy1; do for s in s0 s1; do for set in tuning smb; do
  [ -f out/$mode.$s.$set.done ] && continue
  $P scripts/decode_musvit.py ckpt/musvit40k.ft.$s $set $mode out/$mode.$s.$set.jsonl > logs/$mode.$s.$set.log 2>&1 && touch out/$mode.$s.$set.done
done; done; done
echo ALLDONE >> logs/greedy.status
