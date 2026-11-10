cd /data/nfs/ruggsea/historical-omr
# usage: chain_render_lines.sh <set name under data/datasets> <lines> ; build (ops/render_lines.py), leak checks v1, v2, v1b, v1c, version gate
S=$1; N=$2
echo "build $S $(date -u +%T)"; .venv/bin/python ops/render_lines.py --out data/datasets/$S --lines $N --workers 8 $BUILD_ARGS || { echo "BUILD FAILED $S"; exit 1; }
echo "v1 $(date -u +%T)"; .venv/bin/python train/leak_check_lines.py $S 8 || { echo "V1 FAILED $S"; exit 1; }
echo "v2 $(date -u +%T)"; .venv/bin/python ops/leak_check_lines_v2.py $S 8 --merge || { echo "V2 FAILED $S"; exit 1; }
echo "v1b $(date -u +%T)"; .venv/bin/python ops/leak_check_lines_v1b.py $S 8 --merge || { echo "V1B FAILED $S"; exit 1; }
echo "v1c $(date -u +%T)"; .venv/bin/python ops/leak_check_lines_v1c.py $S 8 --merge || { echo "V1C FAILED $S"; exit 1; }
echo "versions $(date -u +%T)"; .venv/bin/python firewall/leak_record.py $S || { echo "LEAK VERSIONS MISSING $S"; exit 1; }
echo "chain done $S $(date -u +%T)"
