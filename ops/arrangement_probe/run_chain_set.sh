# the chain steps of ops/chain_render_lines.sh (after the build) on data/datasets/$1, 6 workers; train.jsonl must exist
cd /data/nfs/ruggsea/historical-omr
S=$1
echo "v1 $(date -u +%T)"; .venv/bin/python train/leak_check_lines.py $S 6 || { echo "V1 FAILED"; exit 1; }
echo "v2 $(date -u +%T)"; .venv/bin/python ops/leak_check_lines_v2.py $S 6 --merge || { echo "V2 FAILED"; exit 1; }
echo "v1b $(date -u +%T)"; .venv/bin/python ops/leak_check_lines_v1b.py $S 6 --merge || { echo "V1B FAILED"; exit 1; }
echo "versions $(date -u +%T)"; .venv/bin/python firewall/leak_record.py $S || { echo "LEAK VERSIONS MISSING"; exit 1; }
echo "chain done $S $(date -u +%T)"
