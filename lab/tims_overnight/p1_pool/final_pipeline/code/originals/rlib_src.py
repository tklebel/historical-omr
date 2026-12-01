"""Ranker library: feature matrix, three LightGBM objectives, nested song CV, picks.
Scores: higher = better hypothesis. Pick per line = argmax score (ties -> lower beam rank)."""
import os, sys, json, hashlib
import numpy as np, pandas as pd
import lightgbm as lgb
sys.path.insert(0, os.path.dirname(__file__))
from common import PROJ

ID_COLS = ["system", "page_id", "song", "k", "tup", "ed", "ng", "np_"]


def load_feats(names):
    dfs = [pd.read_pickle(f"{PROJ}/results/features/{n}.pkl") for n in names]
    df = pd.concat(dfs, ignore_index=True)
    df = df.sort_values(["system", "page_id", "rank"], kind="stable").reset_index(drop=True)
    df["gid"] = df.groupby(["system", "page_id"], sort=False).ngroup()
    return df


def feat_cols(df, drop=()):
    return [c for c in df.columns if c not in ID_COLS + ["gid"] and c not in drop]


def song_fold(song, k, salt):
    return int(hashlib.sha256(f"{salt}:{song}".encode()).hexdigest(), 16) % k


# ---------- objectives ----------
def pair_index(df):
    """All within-line pairs (i better than j): ed_i < ed_j, weight ed_j - ed_i."""
    I, J, W = [], [], []
    ed = df["ed"].to_numpy()
    for _, idx in df.groupby("gid", sort=False).indices.items():
        e = ed[idx]
        a, b = np.meshgrid(np.arange(len(idx)), np.arange(len(idx)), indexing="ij")
        m = e[a] < e[b]
        I.append(idx[a[m]]); J.append(idx[b[m]]); W.append((e[b[m]] - e[a[m]]).astype(float))
    I, J, W = np.concatenate(I), np.concatenate(J), np.concatenate(W)
    return I, J, W / W.mean()


def make_pairwise_obj(I, J, W, n):
    def obj(preds, data):
        d = preds[I] - preds[J]
        s = 1.0 / (1.0 + np.exp(np.clip(d, -50, 50)))  # sigma(-d)
        g = np.bincount(I, -W * s, n) + np.bincount(J, W * s, n)
        hh = W * s * (1 - s)
        h = np.bincount(I, hh, n) + np.bincount(J, hh, n)
        return g, np.maximum(h, 1e-6)
    return obj


def lambdarank_labels(df):
    # relevance = 7 - (dense-min rank of ed within line); clipped at 0
    r = df.groupby("gid")["ed"].rank(method="min").to_numpy() - 1
    return np.clip(7 - r, 0, 30).astype(int)


CONFIGS = {f"{o}_{s}": (o, s) for o in ("pair", "reg", "lrank") for s in ("small", "large")}
SIZE = {"small": dict(num_boost_round=200, num_leaves=15), "large": dict(num_boost_round=600, num_leaves=31)}


def fit(df, cols, cfg, threads=4, seed=0):
    obj, size = CONFIGS[cfg]
    X = df[cols].to_numpy(np.float32)
    p = dict(learning_rate=0.03, num_leaves=SIZE[size]["num_leaves"], min_data_in_leaf=40, feature_fraction=0.8,
             bagging_fraction=0.8, bagging_freq=1, seed=seed, verbose=-1, num_threads=threads, deterministic=True,
             force_row_wise=True)
    nr = SIZE[size]["num_boost_round"]
    if obj == "pair":
        I, J, W = pair_index(df)
        p["objective"] = make_pairwise_obj(I, J, W, len(df))
        ds = lgb.Dataset(X, label=np.zeros(len(df)), free_raw_data=False)
        m = lgb.train(p, ds, nr)
        return ("pair", m)
    if obj == "reg":
        y = df["ed"].to_numpy(float) - df.groupby("gid")["ed"].transform("mean").to_numpy(float)
        p["objective"] = "regression"
        m = lgb.train(p, lgb.Dataset(X, label=y), nr)
        return ("reg", m)
    if obj == "lrank":
        y = lambdarank_labels(df)
        sizes = df.groupby("gid", sort=False).size().to_numpy()
        p.update(objective="lambdarank", lambdarank_truncation_level=8, label_gain=list(range(0, 64)),
                 eval_at=[1])
        m = lgb.train(p, lgb.Dataset(X, label=y, group=sizes), nr)
        return ("lrank", m)
    raise ValueError(obj)


def score(model, df, cols):
    kind, m = model
    s = m.predict(df[cols].to_numpy(np.float32))
    return -s if kind == "reg" else s


def picks(df, s):
    """Return index LABELS (of df) of the picked hypothesis per gid (argmax score, ties -> lower rank)."""
    d = pd.DataFrame({"gid": df["gid"].to_numpy(), "s": s, "rank": df["rank"].to_numpy()}, index=df.index)
    d = d.sort_values(["gid", "s", "rank"], ascending=[True, False, True], kind="stable")
    return d.groupby("gid", sort=False).head(1).index.to_numpy()


def pooled_rows(df, idx):
    e = df["ed"].to_numpy()[idx].sum(); n = (df["ng"].to_numpy()[idx] + df["np_"].to_numpy()[idx]).sum()
    return e / n
