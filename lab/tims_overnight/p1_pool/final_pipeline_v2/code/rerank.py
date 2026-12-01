"""FROZEN reranking: frozen LightGBM model -> one pick per line (argmax score; ties -> lower 'rank' = medoid-score rank), as
scripts/rlib.score / rlib.picks. Usage: rerank.py <features.pkl> <model.lgb.txt> <model.json> <out_picks.jsonl>"""
import json, sys
import numpy as np, pandas as pd
import lightgbm as lgb
fr, mf, meta, out = sys.argv[1:5]
import os; os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
M = json.load(open(meta)); df = pd.read_pickle(fr)
X = df[M["features"]].to_numpy(np.float32)
s = lgb.Booster(model_file=mf).predict(X)
s = -s if M["kind"] == "reg" else s
d = pd.DataFrame({"gid": df["gid"].to_numpy(), "s": s, "rank": df["rank"].to_numpy()}, index=df.index)
d = d.sort_values(["gid", "s", "rank"], ascending=[True, False, True], kind="stable")
top = df.loc[d.groupby("gid", sort=False).head(1).index]
with open(out, "w") as f:
    for p, k in zip(top["page_id"], top["k"]):
        f.write(json.dumps({"page_id": p, "k": int(k)}) + "\n")
print("picks", len(top))
