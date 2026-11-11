"""Paired comparison of two model families on tuning-dev from the ledger's per-page result files (session tool, NOT the signed Part G tool): per line, ed and numsyms are pooled over the seeds of each family; the difference of the pooled NEDs is bootstrapped over songs (2,000 resamples, seed 0, whole songs resampled, same songs for both families).
usage: python ops/paired_format.py <model A> <model B>   (prints NED A, NED B, A-B and its 95% interval; negative = A lower = better)"""
import json
import random
import sys
from collections import defaultdict
rows = [json.loads(l) for l in open("data/eval/tuning_ledger.jsonl")]
def pooled(model):
    pg = defaultdict(lambda: [0, 0, None])
    n = 0
    for r in rows:
        if r.get("model") == model and r.get("harness_hash") == "47ede4e5f495926e":
            n += 1
            for p in json.load(open(r["path"]))["pages"]:
                x = pg[p["page_id"]]; x[0] += p["ed"]; x[1] += p["numsyms"]; x[2] = p["song"]
    return n, pg
(na, A), (nb, B) = pooled(sys.argv[1]), pooled(sys.argv[2])
assert set(A) == set(B) and len(A) == 1396, "pages differ"
songs = defaultdict(list)
for pid, x in A.items():
    songs[x[2]].append(pid)
ned = lambda D, ids: sum(D[i][0] for i in ids) / sum(D[i][1] for i in ids)
allids = list(A)
rng = random.Random(0); keys = sorted(songs); diffs = []
for _ in range(2000):
    ids = [i for s in (rng.choice(keys) for _ in keys) for i in songs[s]]
    diffs.append(ned(A, ids) - ned(B, ids))
diffs.sort()
print(json.dumps({"A": sys.argv[1], "seeds_A": na, "B": sys.argv[2], "seeds_B": nb, "ned_A": round(ned(A, allids), 4), "ned_B": round(ned(B, allids), 4),
                  "diff_A_minus_B": round(ned(A, allids) - ned(B, allids), 4), "ci95": [round(diffs[49], 4), round(diffs[1949], 4)], "songs": len(keys)}))
