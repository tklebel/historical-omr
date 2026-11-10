# probe step 3c: scratch set = hand-verified version lines + planted lines; then the chain steps exactly as ops/chain_render_lines.sh (build step replaced)
cd /data/nfs/ruggsea/historical-omr
S=arrangement-leak-probe
D=data/datasets/$S
.venv/bin/python - <<'P'
import json
D = "data/datasets/arrangement-leak-probe/"
rows = [json.loads(l) for l in open(D + "versions_lines.jsonl")] + [json.loads(l) for l in open(D + "planted_lines.jsonl")]
with open(D + "train.jsonl", "w") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(rows), "rows in train.jsonl")
P
echo "v1 $(date -u +%T)"; .venv/bin/python train/leak_check_lines.py $S 6 || { echo "V1 FAILED"; exit 1; }
echo "v2 $(date -u +%T)"; .venv/bin/python ops/leak_check_lines_v2.py $S 6 --merge || { echo "V2 FAILED"; exit 1; }
echo "v1b $(date -u +%T)"; .venv/bin/python ops/leak_check_lines_v1b.py $S 6 --merge || { echo "V1B FAILED"; exit 1; }
echo "versions $(date -u +%T)"; .venv/bin/python firewall/leak_record.py $S || { echo "LEAK VERSIONS MISSING"; exit 1; }
echo "chain done $(date -u +%T)"
