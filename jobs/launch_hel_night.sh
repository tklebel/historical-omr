#!/bin/bash
# Run on artemis (hel has no gh). Usage: jobs/launch_hel_night.sh [issue] [prereg json] [start script]
# Refreshes the A07 stamp here, fails loudly if it cannot, then starts the hel night script over ssh (it waits for 19:00Z itself).
set -euo pipefail
cd /data/nfs/ruggsea/historical-omr
issue=${1:-34}; prereg=${2:-train/prereg/stage2_format_c.json}; script=${3:-jobs/hel_start_format2b.sh}
.venv/bin/python ops/gpu_gate.py "$issue" "$prereg" --stamp
ssh hel "cd /data/nfs/ruggsea/historical-omr && ! ps -eo args | awk '\$1==\"/bin/bash\" && \$2==\"$script\"' | grep -q . && { setsid nohup $script > /tmp/$(basename $script).out 2>&1 < /dev/null & echo started; } || echo already-running"
