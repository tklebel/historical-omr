#!/bin/bash
cd /data/nfs/ruggsea/historical-omr
for l in GT oracle.lmx zeus.lenient smt.s0 smt.s1 smt.s2 vlm7b.s0 vlm7b.s1 vlm7b.s2; do
  .venv/bin/python ops/band/full.py $l > tmp/band/full/$l.log 2>&1; echo "EXIT $? $l" >> tmp/band/full/run_all.log
done
