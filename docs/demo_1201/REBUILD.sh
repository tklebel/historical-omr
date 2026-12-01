#!/usr/bin/env bash
# Rebuild the demo page and the offline fallback for one run folder (manifest.json + last.pt). Under 10 minutes.
#   docs/demo_1201/REBUILD.sh <run_dir> [work_dir]
# Writes docs/demo_1201/page/ and docs/demo_1201/fallback/ (public: no SMB panels, SMB is CC-BY-NC) and the full private bundle (with SMB) to
# /data/nfs/datasets/historical-omr/shared/demo_1201/full/. Decode needs a card with >= 12 GB free under flock /tmp/curve_watch_gpu<i>.lock (waits up to 15 min).
set -euo pipefail
RUN=$(readlink -f "${1:?usage: REBUILD.sh <run_dir> [work_dir]}")
HERE=$(cd "$(dirname "$0")" && pwd)
REPO=$(cd "$HERE/../.." && pwd)
SHARED=/data/nfs/datasets/historical-omr/shared/demo_1201
WORK=${2:-$SHARED/work/$(basename "$RUN")}
PY=${DEMO_PY:-/data/nfs/ruggsea/historical-omr/.venv/bin/python}
GPUPY=${DEMO_GPU_PY:-/data/nfs/ruggsea/historical-omr/.venv-gpu/bin/python}
[ -f "$RUN/manifest.json" ] && [ -f "$RUN/last.pt" ] || { echo "REFUSED: $RUN needs manifest.json and last.pt"; exit 2; }
[ -e "$REPO/data" ] || ln -s /data/nfs/ruggsea/historical-omr/data "$REPO/data"   # bulk data is not in git; /data is in .gitignore
mkdir -p "$WORK"
cd "$REPO"
if [ ! -f "$WORK/decoded.jsonl" ]; then
  end=$((SECONDS + 900)); done_=0
  while [ $SECONDS -lt $end ] && [ $done_ = 0 ]; do
    for g in 2 3 0 1; do
      used=$(nvidia-smi -i $g --query-gpu=memory.used --format=csv,noheader,nounits); tot=$(nvidia-smi -i $g --query-gpu=memory.total --format=csv,noheader,nounits)
      [ $((tot - used)) -ge 12000 ] || continue
      if flock -n /tmp/curve_watch_gpu$g.lock env CUDA_VISIBLE_DEVICES=$g "$GPUPY" ops/demo_page.py "$RUN" "$WORK" --decode-only ${DEMO_DECODE_FLAG:-}; then done_=1; break; fi
    done
    [ $done_ = 1 ] || sleep 20
  done
  [ -f "$WORK/decoded.jsonl" ] || { echo "no GPU card free within 15 minutes"; exit 3; }
fi
"$PY" ops/demo_page.py "$RUN" "$WORK"
# public copy in git
rm -rf "$HERE/page" "$HERE/fallback"; mkdir -p "$HERE/page" "$HERE/fallback/panels"
cp -r "$WORK/public/panels" "$HERE/page/"; cp "$WORK/public/page.html" "$HERE/page/"
cp "$WORK/public/panels/"*.png "$HERE/fallback/panels/"; cp "$WORK/public/page_inline.html" "$HERE/fallback/printable.html"
"$PY" - "$WORK" "$HERE/results_public.json" <<'P'
import json, sys
r = json.load(open(sys.argv[1] + "/results.json"))
r["lines"] = [l for l in r["lines"] if l["set"] != "smb"]
for l in r["lines"]:
    l.pop("lmx", None)
json.dump(r, open(sys.argv[2], "w"), indent=1)
P
# full private bundle (SMB panels included)
rm -rf "$SHARED/full"; mkdir -p "$SHARED/full"
cp -r "$WORK/panels" "$WORK/page.html" "$WORK/page_inline.html" "$WORK/results.json" "$WORK/decoded.jsonl" "$SHARED/full/"
echo "built from $RUN: $HERE/page/page.html  $HERE/fallback/printable.html  $SHARED/full/page_inline.html"
