#!/usr/bin/env bash
# usage: grid_run_one.sh q_NN.txt -> out_NN.jsonl + out_NN.err, on the self-hosted engine only. Skips a batch already done.
# Gate: the batch must pass grid_check.py (every claimed probe is in the request log) and leave no new file in the repo
# root; otherwise its output goes to rejected_engine/ and STOP is written, which makes every later batch exit at once.
set -u
q="$1"; d=$(dirname "$q"); n=$(basename "$q" .txt | sed 's/^q_//')
[ -e "$d/STOP" ] && exit 0
[ -s "$d/out_$n.jsonl" ] && exit 0
before=$(ls -A | sort)
PI_WORKER_PRIMARY=${GRID_ENGINE:-local/local-engine} PI_WORKER_FALLBACKS="" PI_WORKER_TIMEOUT=3600 \
  ~/claude-code-config/bin/pi-worker.sh "$(cat "$q")" > "$d/.out_$n.tmp" 2> "$d/out_$n.err"
rc=$?; echo "EXIT $rc" >> "$d/out_$n.err"
grep '^{' "$d/.out_$n.tmp" > "$d/.out_$n.rows"
new=$(comm -13 <(echo "$before") <(ls -A | sort))
if [ -n "$new" ] || [ ! -s "$d/.out_$n.rows" ] || ! uv run python registry/sweep/grid_check.py "$d/.out_$n.rows" >> "$d/out_$n.err" 2>&1; then
  mkdir -p "$d/rejected_engine"; mv "$d/.out_$n.tmp" "$d/rejected_engine/out_$n.raw"; mv "$d/.out_$n.rows" "$d/rejected_engine/out_$n.rows"
  echo "batch $n rejected at $(date -u +%FT%TZ): new root files [$new], see out_$n.err" > "$d/STOP"; exit 1
fi
mv "$d/.out_$n.rows" "$d/out_$n.jsonl"; rm -f "$d/.out_$n.tmp"
