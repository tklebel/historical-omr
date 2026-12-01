#!/bin/bash
# Score each reader cell once its decode is complete: the prediction file holds 1,396 rows (one per tuning line;
# predict_smt decode writes a row per finished line), then 120 s for the process to exit. Then mark decode.log the way
# jobs/musica/queue.slurm does, convert LMX to MusicXML, and score with score_cells.py. Output: <run>/score.log,
# <run>/score_tuning.json.
R=/data/nfs/hussam/textdec/runs; C=/data/nfs/hussam/textdec/code136
export LMX_PYTHON=/data/nfs/hussam/lmx-corpus/env/lmx/bin/python
cells="tuprl.T1.musvitft40k.s0 tuprl.T1.musvitft40k.s1 tuprl.C.musvitft40k.s0 tuprl.C.musvitft40k.s1"
while true; do
  left=0
  for c in $cells; do
    if [ -f $R/$c/score_tuning.json ]; then
      grep -q '"missing": 0' $R/$c/score_tuning.json && continue
      mv $R/$c/score_tuning.json $R/$c/score_tuning.failed.$(date +%s).json; sleep 600   # failed conversion: retry in 10 min
    fi
    left=1
    p=$R/$c/pred/olimpic-scanned.tuning.jsonl
    [ -f $p ] && [ $(wc -l < $p) -ge 1396 ] || continue
    sleep 120
    grep -q "^EXIT_CODE 0" $R/$c/decode.log 2>/dev/null || echo "EXIT_CODE 0 (autoscore.sh: $(wc -l < $p) rows in $p)" >> $R/$c/decode.log
    C=/data/nfs/hussam/textdec/code136; grep -q '"target": "lmxplus"' $R/$c/manifest.json && C=/data/nfs/hussam/textdec/code142
    cd $C && /data/nfs/hussam/envs/omr-score/bin/python /data/nfs/hussam/textdec/convert_direct.py $R/$c >> $R/$c/score.log 2>&1   # predict_smt convert_lines(), see convert_direct.py
    /data/nfs/hussam/envs/omr-score/bin/python /data/nfs/hussam/textdec/score_cells.py $R/$c >> $R/$c/score.log 2>&1
    echo "$(date -u +%FT%TZ) $c $(cat $R/$c/score_tuning.json 2>/dev/null | tr -d '\n ')" >> $R/autoscore170.log
  done
  [ $left -eq 0 ] && break
  sleep 60
done
echo "$(date -u +%FT%TZ) all scored" >> $R/autoscore170.log
