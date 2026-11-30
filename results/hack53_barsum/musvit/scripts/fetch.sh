#!/bin/bash
# read-only copy of the two MuSViT 40k checkpoints + manifests + the encoder config from Linz scratch
set -e
D=/scratch/fs201276/rl41113/omr-runs
cd /data/nfs/tims/historical-omr-errors/ceil_h53_musvit/ckpt
for r in musvit40k.ft.s0 musvit40k.ft.s1; do
  mkdir -p $r
  scp -q musica-lnz:$D/$r/last.pt musica-lnz:$D/$r/manifest.json musica-lnz:$D/$r/decode.log $r/
  scp -q musica-lnz:$D/$r/pred/olimpic-scanned.tuning.jsonl $r/stored_tuning.jsonl
done
mkdir -p musvit && scp -q musica-lnz:$D/musvit/config.json musica-lnz:$D/musvit/README.md musvit/
ssh musica-lnz "md5sum $D/musvit40k.ft.s0/last.pt $D/musvit40k.ft.s1/last.pt" > remote_md5.txt
md5sum musvit40k.ft.s0/last.pt musvit40k.ft.s1/last.pt > local_md5.txt
echo DONE
