#!/bin/bash
# Proof that a test suite catches a deliberately broken guarantee: copy the repo to a scratch dir,
# apply one sed mutation to one file, run the given tests, and report RED (good) or GREEN (test is blind).
# usage: ops/mutate.sh <file> <sed-expr> <pytest args...>
set -u
src=$(cd "$(dirname "$0")/.." && pwd); file=$1; expr=$2; shift 2
work=$(mktemp -d); trap 'rm -rf "$work"' EXIT
rsync -a --exclude data --exclude .venv --exclude .git --exclude .claude --exclude __pycache__ --exclude .pytest_cache "$src/" "$work/"
before=$(md5sum < "$work/$file"); sed -i "$expr" "$work/$file"
[ "$before" = "$(md5sum < "$work/$file")" ] && { echo "MUTATION DID NOT APPLY: $expr"; exit 2; }
(cd "$work" && timeout 120 "$src/.venv/bin/python" -m pytest -q -x "$@" >/dev/null 2>&1); rc=$?
if [ $rc -eq 0 ]; then
  echo "GREEN (blind!)  $file  $expr"; exit 1
elif [ $rc -eq 124 ]; then
  echo "RED (timeout)   $file  $expr"   # caught only by hanging past 120 s: weaker than a failed assertion
else
  echo "RED (caught)    $file  $expr"
fi
