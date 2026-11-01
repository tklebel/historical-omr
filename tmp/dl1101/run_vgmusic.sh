#!/bin/bash
cd /data/nfs/ruggsea/historical-omr
export PYTHONPATH=$PWD
for i in 00 01 02; do
  .venv/bin/python -m ingest.list_fetch www.vgmusic.com vgmusic-nes-$i tmp/dl1101/vgmusic_nes_$i.json || exit 1
done
