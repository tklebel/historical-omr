#!/bin/bash
# score every finished decode file with the pinned scorer (score_hyps.py), as soon as its .done marker exists
cd /data/nfs/tims/historical-omr-errors/ceil_h53_musvit
export LMX_PYTHON=/data/nfs/tims/historical-omr-errors/lmx313/bin/python
P=/data/nfs/tims/historical-omr-errors/.venv/bin/python
man() { [ "$1" = tuning ] && echo /data/nfs/datasets/historical-omr/eval/olimpic-scanned/manifest.jsonl || echo out/smb.manifest.jsonl; }
todo="greedy greedy1 beam8"
while true; do
  left=0
  for mode in $todo; do for s in s0 s1; do for set in tuning smb; do
    k=$mode.$s.$set
    [ -f out/$k.scored.done ] && continue
    left=1
    [ -f out/$k.done ] || continue
    MAN=$(man $set) $P scripts/score_hyps.py out/$k.jsonl out/$k.scored.jsonl out/xml/$k 64 > logs/score.$k.log 2>&1 && touch out/$k.scored.done
  done; done; done
  [ $left = 0 ] && break
  sleep 30
done
echo ALLDONE >> logs/score.status
