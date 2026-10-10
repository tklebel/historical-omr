#!/usr/bin/env bash
# usage: run_one.sh q_NN.txt -> out_NN.jsonl + out_NN.err; skips a batch already done. Engine: the self-hosted model only.
set -u
q="$1"; d=$(dirname "$q"); n=$(basename "$q" .txt | sed 's/^q_//')
[ -s "$d/out_$n.jsonl" ] && exit 0
PI_WORKER_PRIMARY=local/qwen3-30b-local PI_WORKER_FALLBACKS="" PI_WORKER_TIMEOUT=3600 \
  ~/claude-code-config/bin/pi-worker.sh "$(cat "$q")" > "$d/.out_$n.tmp" 2> "$d/out_$n.err"
rc=$?; echo "EXIT $rc" >> "$d/out_$n.err"
mv "$d/.out_$n.tmp" "$d/out_$n.jsonl"
