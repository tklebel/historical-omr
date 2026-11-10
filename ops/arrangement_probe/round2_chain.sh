# round 2: render the verified versions, add the planted lines of round 1 (same lines, rerun), run the chain steps on data/datasets/arrangement-leak-probe-r2
cd /data/nfs/ruggsea/historical-omr
mkdir -p data/datasets/arrangement-leak-probe-r2
.venv/bin/python ops/arrangement_probe/render_versions2.py || exit 1
.venv/bin/python - <<'P'
import json, shutil
D = "data/datasets/arrangement-leak-probe-r2/"
shutil.copy("data/datasets/arrangement-leak-probe/planted_lines.jsonl", D + "planted_lines.jsonl")
rows = [json.loads(l) for l in open(D + "versions_lines.jsonl")] + [json.loads(l) for l in open(D + "planted_lines.jsonl")]
with open(D + "train.jsonl", "w") as f:
    for r in rows: f.write(json.dumps(r, ensure_ascii=False) + "\n")
print(len(rows), "rows in train.jsonl")
P
bash ops/arrangement_probe/run_chain_set.sh arrangement-leak-probe-r2
