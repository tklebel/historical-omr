#!/bin/bash
cd /data/nfs/ruggsea/historical-omr
.venv/bin/python train/kern_target.py build-olimpic; echo "build exit $?"
.venv/bin/python train/normalise_dialect.py olimpic-synthetic; echo "norm exit $?"
echo ALL_DONE
