#!/bin/bash
# one line: project du (KB, apparent) against the 1 TB cap, and the shared /data/nfs percentage (not our budget)
cd "$(dirname "$0")/.." && mkdir -p data/ops
echo "project_du_kb=$(du -sk --apparent-size . | cut -f1) cap_kb=1000000000 shared_pct=$(df --output=pcent /data/nfs | tail -1 | tr -dc 0-9)" > data/ops/disk_report.txt.tmp && mv data/ops/disk_report.txt.tmp data/ops/disk_report.txt
