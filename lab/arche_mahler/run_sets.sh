#!/bin/bash
P=/data/scratch/tklebel/arche_mahler; C=$P/code; E=$HOME/.venvs/mahler-omr; REPO=/data/nfs/tklebel/10-one-off-analysis/mahler-wunderhorn-omr/repo
RUN=/data/nfs/datasets/historical-omr/shared/demo_1201/runs/hero1.mix50.s0.avgB; N=hero1.mix50.s0.avgB.beam8rerank.pianocrop; K=8
mkdir -p $P/logs $P/work; cd $P; export LMX_PYTHON=$E/lmx/bin/python
step() { echo "$(date -u +%T) $1" >> $P/logs/steps.log; }
step download; python3 -I $C/fetch_sets.py $P/scans > logs/fetch.log 2>&1 || { echo "PIPE_FAIL fetch" > logs/done; exit 1; }
step prep; $E/gpu/bin/python -I $C/prep_pages.py $P/scans $P/work > logs/prep.log 2>&1 || { echo "PIPE_FAIL prep" > logs/done; exit 1; }
step find; for i in $(seq 0 7); do CUDA_VISIBLE_DEVICES= OMP_NUM_THREADS=8 $E/homr/bin/python $C/find_units.py $P/work/manifest.jsonl $P/work/units.$i.json $i 8 > logs/units.$i.log 2>&1 & done; wait
$E/gpu/bin/python $C/piano_systems.py $P > logs/piano_systems.log 2>&1 || { echo "PIPE_FAIL systems" > logs/done; exit 1; }
step decode; for i in $(seq 0 $((K-1))); do
  awk -v i=$i -v k=$K 'NR%k==i' work/manifest.jsonl > work/manifest.p$i.jsonl
  (cd $REPO && CUDA_VISIBLE_DEVICES=$((i%2)) OMP_NUM_THREADS=4 $E/gpu/bin/python $C/page_beam_rerank.py $REPO $RUN $P/work/manifest.p$i.jsonl $P/work/systems.piano.json $P/work/crops_piano $P/work/sys.p$i.$N 8 > $P/logs/decode.p$i.log 2>&1) &
done; wait
cat work/sys.p?.$N.jsonl > work/systems.$N.jsonl; cat work/sys.p?.$N.nbest.jsonl > work/systems.$N.nbest.jsonl
step join; (cd $REPO && $E/gpu/bin/python ops/page_reader.py join $RUN $P/work/systems.piano.json $P/work/systems.$N.jsonl $P/out/$N > $P/logs/join.log 2>&1); J=$?
step render; $E/gpu/bin/python $C/render_compare.py $P $N $P/compare > logs/render.log 2>&1
step end; echo "PIPE_DONE join_exit $J render_exit $?" > logs/done
