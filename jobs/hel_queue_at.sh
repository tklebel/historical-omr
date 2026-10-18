#!/bin/bash
# Work through a queue file on one hel card: each line "<run name> <train_smt.py args...>"; per run: train, then
# decode tuning-dev. A run whose log already ends in "EXIT_CODE 0" for both steps is skipped (re-runnable; train_smt
# resumes from last.pt). Scoring (needs music21 + the harness) runs on artemis afterwards.
# Same as hel_queue.sh but runs inside an old-code worktree (issue #30: code b34fce0 in tmp/wt-b34fce0, whose
# data/raw, data/datasets, train/runs and .venv-gpu link to the main tree).
# usage (on hel): setsid nohup jobs/hel_queue_at.sh <card> <queue file, absolute> <worktree> &
card=$1 queue=$2 root=$3
cd "$root" || exit 1
while read -r name args; do
  [ -z "$name" ] && continue
  dir=train/runs/$name; mkdir -p "$dir"
  grep -q "EXIT_CODE 0" "$dir/train.log" 2>/dev/null || jobs/hel_run.sh "$card" "$dir/train.log" .venv-gpu/bin/python train/train_smt.py $args --out "$dir"
  grep -q "EXIT_CODE 0" "$dir/train.log" || { echo "$(date -u +%FT%TZ) $name train failed or stopped" >> "jobs/hel_queue.$card.log"; break; }
  grep -q "EXIT_CODE 0" "$dir/decode.log" 2>/dev/null || jobs/hel_run.sh "$card" "$dir/decode.log" .venv-gpu/bin/python train/predict_smt.py decode "$dir" olimpic-scanned tuning
  echo "$(date -u +%FT%TZ) $name done" >> "jobs/hel_queue.$card.log"
done < "$queue"
echo "$(date -u +%FT%TZ) queue end" >> "jobs/hel_queue.$card.log"
