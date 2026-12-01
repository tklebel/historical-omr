#!/bin/bash
# Wait for each start's decode, score greedy and beam-8 hypotheses (48 workers each), then aggregate. Usage: score_all.sh s0 s1 s2
set -u
cd /data/nfs/tims/historical-omr-errors/ceil_h53_smb
export MAN=/data/nfs/tims/historical-omr-errors/ceil_h53_smb/out/manifest_smb_remapped.jsonl
PY=/data/nfs/tims/historical-omr-errors/.venv/bin/python
for s in "$@"; do
  while [ ! -f out/$s/DECODE_DONE ]; do sleep 30; done
  mkdir -p out/$s/xml_greedy out/$s/xml_beam8
  $PY scripts/score_hyps.py out/$s/greedy.jsonl out/$s/greedy_scored.jsonl out/$s/xml_greedy 48 > logs/$s.score_greedy.log 2>&1
  $PY scripts/score_hyps.py out/$s/beam8.jsonl out/$s/beam8_scored.jsonl out/$s/xml_beam8 64 > logs/$s.score_beam.log 2>&1
  echo "SCORED $s $(wc -l < out/$s/greedy_scored.jsonl) $(wc -l < out/$s/beam8_scored.jsonl)" >> logs/score_all.log
done
$PY scripts/aggregate.py out "$@" > logs/aggregate.log 2>&1
echo ALLDONE >> logs/score_all.log
