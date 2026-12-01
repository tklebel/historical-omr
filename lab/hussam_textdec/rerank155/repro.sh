export LMX_PYTHON=/data/nfs/hussam/lmx-corpus/env/lmx/bin/python
cd /data/nfs/hussam/textdec/code142
for r in a1 a3; do
  /data/nfs/hussam/envs/omr-score/bin/python /data/nfs/hussam/textdec/convert_direct.py /data/nfs/hussam/textdec/rerank/pretrain.$r.s0.greedy
  /data/nfs/hussam/envs/omr-score/bin/python /data/nfs/hussam/textdec/score_cells.py /data/nfs/hussam/textdec/rerank/pretrain.$r.s0.greedy
  /data/nfs/hussam/envs/omr-score/bin/python /data/nfs/hussam/textdec/rerank/score_hyps.py ../runs/pretrain.$r.s0/pred/olimpic-scanned.tuning.jsonl - /data/nfs/hussam/textdec/rerank/scored/$r.greedy.jsonl /data/nfs/hussam/textdec/rerank/xml/$r.greedy 64
done
