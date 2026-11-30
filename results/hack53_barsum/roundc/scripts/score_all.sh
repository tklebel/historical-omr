#!/bin/bash
cd /data/nfs/tims/historical-omr-errors/ceil_h53_roundc
PY=../.venv/bin/python
for r in beat3.agerender.s1 beat3.agerender.s2; do
  $PY scripts/score_hyps.py out/$r/beam8.jsonl out/$r/beam8_scored.jsonl out/$r/xml_beam8 96 > logs/$r.score_beam8.log 2>&1
  $PY scripts/score_hyps.py out/$r/greedy.jsonl out/$r/greedy_scored.jsonl out/$r/xml_greedy 96 > logs/$r.score_greedy.log 2>&1
done
$PY scripts/consensus_pairs.py out/consensus_pairs.jsonl 96 s0:out/beat2.agerender.s0/beam8_scored.jsonl:out/beat2.agerender.s0/xml_beam8 s1:out/beat3.agerender.s1/beam8_scored.jsonl:out/beat3.agerender.s1/xml_beam8 s2:out/beat3.agerender.s2/beam8_scored.jsonl:out/beat3.agerender.s2/xml_beam8 > logs/consensus.log 2>&1
$PY scripts/analyze.py out ../ceil_h53_roundc/results > logs/analyze.log 2>&1
echo DONE > logs/score_all.done
