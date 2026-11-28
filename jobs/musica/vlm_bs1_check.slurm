#!/bin/bash
# Bound the mixed-batch effect of the S4 decode (first 1,136 lines at batch 4, the rest at batch 1): re-decode 50 of those first 1,136 lines at batch 1
# and compare with the stored predictions. usage: sbatch --dependency=afterany:228988 -J s4-bs1-check jobs/musica/vlm_bs1_check.slurm
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 01:00:00
#SBATCH -o /data/fs201045/rl41113/historical-omr/jobs/musica/vlm_bs1_check.%j.log
source ~/musica-env.sh
cd $MUSICA_ROOT/historical-omr
source $MUSICA_ROOT/venvs/omr-vlm/bin/activate
export PYTHONUNBUFFERED=1 WANDB_MODE=disabled OMR_JOB=lnz-$SLURM_JOB_ID OMR_ATTN=eager
SRC=/scratch/fs201276/rl41113/omr-runs/beat1.vlm512.s0
D=/scratch/fs201276/rl41113/omr-runs/beat1.vlm512.s0.bs1check
rm -rf $D; mkdir -p $D/pred; ln -s $SRC/last.pt $D/last.pt; cp $SRC/manifest.json $D/manifest.json
export OMR_SMT_HEIGHT=$(python3 -c "import json,sys;print(int(json.load(open(sys.argv[1])).get('height',256)))" "$D/manifest.json")
# the first 1,136 lines of the prediction file are the ones decoded at batch 4 (the resume appends the rest); take every 22nd (50 lines);
# the new pred file holds every other line, so decode() skips them and decodes only the 50 at batch 1
python3 - "$SRC/pred/olimpic-scanned.tuning.jsonl" "$D/pred/olimpic-scanned.tuning.jsonl" <<'PY'
import json, sys
L = open(sys.argv[1]).read().splitlines()
assert len(L) == 1396, len(L)
pick = set(range(0, 1100, 22))   # 50 lines, all inside the first 1,136 (11-28: range(0, 1136, 22) is 52 lines, the assert failed and the job decoded everything until the time limit)
assert len(pick) == 50
open(sys.argv[2], "w").write("\n".join(l for i, l in enumerate(L) if i not in pick) + "\n")
json.dump([json.loads(L[i])["page_id"] for i in sorted(pick)], open(sys.argv[2] + ".ids", "w"))
PY
[ -s "$D/pred/olimpic-scanned.tuning.jsonl.ids" ] || { echo "PREP FAILED: no ids file"; exit 1; }
python train/train_vlm.py decode "$D" olimpic-scanned tuning --batch 1 > "$D/decode.log" 2>&1; echo "EXIT_CODE $?" >> "$D/decode.log"
python3 - "$SRC/pred/olimpic-scanned.tuning.jsonl" "$D/pred/olimpic-scanned.tuning.jsonl" "$D/pred/olimpic-scanned.tuning.jsonl.ids" <<'PY' | tee "$D/compare.txt"
import json, sys
A = {json.loads(l)["page_id"]: json.loads(l) for l in open(sys.argv[1])}
B = {json.loads(l)["page_id"]: json.loads(l) for l in open(sys.argv[2])}
ids = json.load(open(sys.argv[3]))
diff = [i for i in ids if A[i]["lmx"] != B[i]["lmx"]]
print(f"batch-1 re-decode of 50 lines decoded at batch 4: {len(diff)} of 50 predictions differ")
print("differing page_ids:", diff[:10])
PY
