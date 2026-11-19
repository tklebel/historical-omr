#!/bin/bash
# One probe of robots.txt per big-infrastructure host behind a 403 wall (D-2026-11-19-a): usage ops/wall_probe.sh HOST...
# ingest/polite.py decides: cool-off not over = refused without a request; over = one restart at quarter rate (cycles 1-3) or a daily try at 1 req/s. Every answer lands in data/polite/<host>.rate.log.
cd "$(dirname "$0")/.." || exit 1
export GRID_TASK=big-host-cycle
for h in "$@"; do
  echo "== $h $(date -u +%FT%TZ)"; .venv/bin/python ops/probe.py "https://$h/robots.txt" --max-bytes 4000 2>&1 | head -6 | cut -c1-240
  tail -1 data/polite/$h.rate.log | cut -c1-120
done
