cd /data/nfs/ruggsea/historical-omr
S=$1
echo "build $S $(date -u +%T)"; .venv/bin/python train/build_source_lines.py --source $S --workers 8 || { echo "BUILD FAILED $S"; exit 1; }
echo "v1 $(date -u +%T)"; .venv/bin/python train/leak_check_lines.py src-$S 8 || { echo "V1 FAILED $S"; exit 1; }
echo "v2 $(date -u +%T)"; .venv/bin/python ops/leak_check_lines_v2.py src-$S 8 --merge || { echo "V2 FAILED $S"; exit 1; }
echo "v1b $(date -u +%T)"; .venv/bin/python ops/leak_check_lines_v1b.py src-$S 8 --merge || { echo "V1B FAILED $S"; exit 1; }
echo "v1c $(date -u +%T)"; .venv/bin/python ops/leak_check_lines_v1c.py src-$S 8 --merge || { echo "V1C FAILED $S"; exit 1; }
echo "versions $(date -u +%T)"; .venv/bin/python firewall/leak_record.py src-$S || { echo "LEAK VERSIONS MISSING $S"; exit 1; }
echo "chain done $S $(date -u +%T)"
