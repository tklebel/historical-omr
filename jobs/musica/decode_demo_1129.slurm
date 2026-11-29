#!/bin/bash
# Hackathon demo decode (D-2026-11-29-f): one run, beat1.agepaper.s2 (the MIDDLE start of the three damage starts, tuning-dev 0.2379; not the mean of three),
# on 20 hand-cropped lines of fetched library scans plus 5 tuning-dev images whose stored predictions must come out identical (check). Output: LMX only, MusicXML is made on artemis.
# Everything this job writes is on /scratch/fs201276 (the Linz fileset fs201045 is at quota). Exit 5 if the check fails, an md5 differs or an output count is short.
# usage: sbatch /scratch/fs201276/rl41113/omr-runs/demo_1129/decode_demo_1129.slurm   (pick-lane and ops/gpu_gate.py first)
#SBATCH -A p201276 -p zen4_0768_h100x4 --qos idle_zen4_0768_h100x4 --gres=gpu:1 -t 00:30:00
#SBATCH -o /scratch/fs201276/rl41113/omr-runs/demo_1129.%j.log
source ~/musica-env.sh && source $MUSICA_VENV/bin/activate
D=/scratch/fs201276/rl41113/omr-runs/demo_1129
RUN=/scratch/fs201276/rl41113/omr-runs/beat1.agepaper.s2
REPO=/data/fs201045/rl41113/historical-omr
mkdir -p $D/tmp $D/xdg
export TMPDIR=$D/tmp XDG_CACHE_HOME=$D/xdg PYTHONDONTWRITEBYTECODE=1 WANDB_MODE=disabled PYTHONUNBUFFERED=1 PYTHONPATH=$REPO:$REPO/train:$REPO/overlay OMR_JOB=lnz-$SLURM_JOB_ID
echo "code commit on Linz: $(cat $REPO/.synced_commit); run $RUN; scoring-code hash: not computed here (no music21 on the GPU host), printed on artemis"
md5=$(md5sum $RUN/last.pt | cut -c1-32); echo "last.pt md5 $md5"
[ "$md5" = 0de1f0e625556f5fc44b995f13a04580 ] || { echo "MD5 MISMATCH: expected 0de1f0e6..."; exit 5; }
cd $D
python ops/decode_images.py decode $RUN check_images.jsonl check_out.jsonl --device cuda --batch 1 || exit 5
python3 - <<'PY' || exit 5
import json
st = json.load(open("five_stored.json")); new = {json.loads(l)["id"]: json.loads(l)["lmx"] for l in open("check_out.jsonl")}
same = sum(new.get(k) == v for k, v in st.items()); print(f"check: {same} of {len(st)} tuning-dev lines identical to the stored predictions")
raise SystemExit(0 if same == len(st) else 1)
PY
python ops/decode_images.py decode $RUN pool_crops.jsonl pool_out.jsonl --device cuda --batch 1 || exit 5
n=$(wc -l < pool_out.jsonl); echo "pool crops decoded: $n of 20"; [ "$n" = 20 ] || { echo "SHORT OUTPUT"; exit 5; }
echo "EXIT_CODE 0"
