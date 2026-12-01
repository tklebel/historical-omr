"""E11 (PREREG/20261201T0312Z-e11-seven-system-pool.md): 7-system pool (5 beams + hero1 greedy + homr e12), tuning only."""
import os, sys, json, base64
from collections import Counter
from multiprocessing import Pool
import numpy as np, pandas as pd
from rapidfuzz.distance import Levenshtein
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import manifest, has_tuplet, samebars_pick, expected, validity, PROJ
from features import tok_stats, TOKSTATS, bar_feats
from rlib import feat_cols
from evallib import rows_to_sel, ned
import cvexp, e10
BEAMS = ["rc_s0", "rc_s1", "rc_s2", "mv_s0", "mv_s1"]; ALLX = ["hero1", "homr", "homrclean"]
EXTRA = [x for x in ALLX if x in (os.environ.get("E11_EXTRA", "hero1,homr").split(","))]
TAG = "" if EXTRA == ["hero1", "homr"] else "_" + "_".join(EXTRA)
# distance files and their extra order; forced-score sources (tag, index) per extra
DISTF = "/dev/shm/p1-reranker/e11/dist_extra2.jsonl" if "homrclean" in EXTRA else "/dev/shm/p1-reranker/e11/dist_extra.jsonl"
XORDER = ["hero1", "homrclean"] if "homrclean" in EXTRA else ["hero1", "homr"]
FSSRC = {"hero1": ("e11extra", 0), "homr": ("e11extra", 1), "homrclean": ("e11homrclean", 0)}
ORDER = ["mv_s1", "mv_s0", "rc_s0", "rc_s1", "rc_s2"] + EXTRA
BIG = 1e4
G = {}


def line_rows(pid):
    cands = G["CANDS"][pid]; SYS = G["SYS"]; n0 = len(cands)
    info = [dict() for _ in range(n0 + 2)]; hyp = [None] * (n0 + 2); allh = []
    for s in BEAMS:
        hs = SYS[s][pid]; sb = samebars_pick(hs)
        for h in hs:
            gi = cands.index(h["lmx"]); hyp[gi] = hyp[gi] or h
            info[gi][s] = (h["rank"], h["logp"] - hs[0]["logp"], int(h["rank"] == 0), int(h is sb), h["logp"] / max(1, h["n_tokens"]))
            allh.append(h)
    for e, x in enumerate(EXTRA):
        r = G["EX"][pid][x]; hyp[n0 + e] = r; info[n0 + e][x] = (0, np.nan, 1, 1, np.nan); allh.append(r)
    nx = len(EXTRA); n = n0 + nx; hyp = hyp[:n]; info = info[:n]
    xi = [XORDER.index(x) for x in EXTRA]
    E = expected(allh)
    D = np.zeros((n, n))
    D[:n0, :n0] = [[BIG if v is None else v for v in row] for row in G["D"][pid]]
    X = G["DX"][pid]
    for e in range(nx):
        D[n0 + e, :n0] = [BIG if v is None else v for v in X["De"][xi[e]]]; D[:n0, n0 + e] = [BIG if v is None else v for v in X["Die"][xi[e]]]
    if nx == 2:
        D[n0, n0 + 1] = BIG if X["Dxx"][0][1] is None else X["Dxx"][0][1]; D[n0 + 1, n0] = BIG if X["Dxx"][1][0] is None else X["Dxx"][1][0]
    S = (D + D.T) / 2; off = ~np.eye(n, dtype=bool)
    sbi = {s: cands.index(samebars_pick(SYS[s][pid])["lmx"]) for s in BEAMS}; sbi.update({x: n0 + e for e, x in enumerate(EXTRA)})
    anch = [sbi[a] for a in ORDER]
    toks = [c.split() for c in cands] + [G["XL"][x].get(pid, "").split() for x in EXTRA]
    TD = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            TD[i, j] = TD[j, i] = Levenshtein.distance(toks[i], toks[j]) / max(1, len(toks[i]), len(toks[j]))
    npv = np.array([h["np"] for h in hyp], float)
    sym = S[:, anch]; symn = sym / np.maximum(1.0, (npv[:, None] + npv[anch][None, :]) / 2); medscore = sym.sum(1)
    best, bs = None, None
    for a in anch:
        sc = sum(S[a, b] for b in anch if b != a)
        if bs is None or sc < bs - 1e-9: best, bs = a, sc
    med = best
    nb = [len(h["bars"]) for h in hyp]; mode_nb = Counter(nb).most_common(1)[0][0]
    nsys = np.array([len(x) for x in info], float)
    fe = np.zeros(n); nt = np.array([len(t) for t in toks], float)
    rows = []
    for i in range(n):
        h = dict(hyp[i]); h["E"] = E; h["valid"] = validity(h, E)
        r = dict(system=f"pool{5 + nx}.tuning", page_id=pid, song=G["man"][pid]["song"], k=i, tup=int(G["tup"][pid]), ed=h["ed"], ng=h["ng"], np_=h["np"])
        for s in BEAMS + EXTRA:
            rk, dl, t1, sbf, lpn = info[i].get(s, (8, np.nan, 0, 0, np.nan))
            r.update({f"rank_{s}": rk, f"dlogp_{s}": dl, f"top1_{s}": t1, f"sb_{s}": sbf, f"lpn_{s}": lpn})
        r.update(n_sys=len(info[i]), n_top1=sum(r[f"top1_{s}"] for s in BEAMS + EXTRA), n_sb=sum(r[f"sb_{s}"] for s in BEAMS + EXTRA),
                 min_rank=min(r[f"rank_{s}"] for s in BEAMS + EXTRA), mean_rank=float(np.mean([r[f"rank_{s}"] for s in BEAMS + EXTRA])),
                 is_extra=int(i >= n0))
        bf = bar_feats(h); r.update(bf)
        r.update(d_nbars_mode=bf["nbars"] - mode_nb, d_nbars_med=bf["nbars"] - nb[med], ok=int(bool(h["ok"])), npred=h["np"],
                 r_npred=h["np"] / max(1.0, float(np.median(npv))), n_tokens=len(toks[i]))
        for j, a in enumerate(ORDER):
            r[f"pd_pa_{a}"] = D[i, anch[j]]; r[f"pd_ap_{a}"] = D[anch[j], i]; r[f"pd_symn_{a}"] = symn[i, j]; r[f"tokd_{a}"] = TD[i, anch[j]]
        r.update(medscore=medscore[i], medscore_n=float(symn[i].sum()), medscore_rank=int((medscore < medscore[i]).sum()),
                 d_medscore_best=medscore[i] - medscore.min(), d_medscore_medoid=medscore[i] - medscore[med],
                 tokd_anchor_sum=float(TD[i, anch].sum()), tokd_pool_mean=float(TD[i].sum() / max(1, n - 1)), is_anchor=int(i in anch),
                 is_medoid=int(i == med), L_pool=n, L_anchor_disagree=float(S[np.ix_(anch, anch)].sum() / (len(anch) * (len(anch) - 1))),
                 L_anchor_distinct=len(set(anch)), L_ntok_med=len(toks[med]))
        for kk, v in zip(TOKSTATS, tok_stats(toks[i])): r["c_" + kk] = v
        ens = 0.0
        for m in BEAMS:
            a = G["FS"][m][pid][i] if i < n0 else G["FSX"][EXTRA[i - n0]][m][pid]
            r.update({f"f_sum_{m}": float(a.sum()), f"f_mean_{m}": float(a.mean()), f"f_min_{m}": float(a.min()), f"f_low_{m}": int((a < np.log(0.5)).sum())})
            ens += float(a.sum())
        r["f_ens"] = ens; fe[i] = ens
        rows.append(r)
    C = np.array([[r["c_" + kk] for kk in TOKSTATS] for r in rows], float); mdn = np.median(C, 0)
    for i, r in enumerate(rows):
        for j, kk in enumerate(TOKSTATS): r["dm_" + kk] = C[i, j] - mdn[j]
    for key in [f"f_sum_{m}" for m in BEAMS] + [f"f_mean_{m}" for m in BEAMS] + ["f_ens"]:
        v = np.array([r[key] for r in rows])
        for i, r in enumerate(rows): r["d" + key] = v[i] - v.max(); r["rk" + key] = int((v > v[i]).sum())
    Sn = S / np.maximum(1.0, (npv[:, None] + npv[None, :]) / 2)
    def wrisk(w):
        W = w[None, :] * off; return (S * W).sum(1) / np.maximum(W.sum(1), 1e-300)
    p1 = np.exp(fe - fe.max()); pt = np.exp(fe / np.maximum(nt, 1) - (fe / np.maximum(nt, 1)).max())
    mb = {"mbr_u": (S * off).sum(1) / max(1, n - 1), "mbr_n": (Sn * off).sum(1) / max(1, n - 1), "mbr_m": wrisk(nsys), "mbr_p1": wrisk(p1),
          "mbr_pt": wrisk(pt), "mbr_nn": np.where(off, S, np.inf).min(1)}
    for key, v in mb.items():
        for i, r in enumerate(rows): r[key] = v[i]; r["d" + key] = v[i] - v.min(); r["rk" + key] = int((v < v[i]).sum())
    for r in rows: r["rank"] = r["medscore_rank"]
    return rows


def load_fs(tag, models):
    FS = {}
    for m in models:
        FS[m] = {}
        for l in open(f"{PROJ}/data/e3/fs.{m}.{tag}.jsonl"):
            r = json.loads(l); a = np.frombuffer(base64.b64decode(r["tok"]), np.float32); o = np.cumsum([0] + r["lens"])
            FS[m][r["page_id"]] = [a[o[i]:o[i + 1]] for i in range(len(r["lens"]))]
    return FS


if __name__ == "__main__":
    base = e10.load_set("tuning")
    G.update(CANDS=base["CANDS"], D=base["D"], SYS=base["SYS"], man=base["man"], tup=base["tup"], FS={m: {p: v[0] for p, v in base["FS"][m].items()} for m in BEAMS})
    G["FSX"] = {}
    for x in EXTRA:
        tag, ix = FSSRC[x]; F = load_fs(tag, BEAMS)
        G["FSX"][x] = {m: {p: v[ix] for p, v in F[m].items()} for m in BEAMS}
    G["DX"] = {json.loads(l)["page_id"]: json.loads(l) for l in open(DISTF)}
    EXr = {}
    import glob
    for r in (json.loads(l) for fn in glob.glob("/dev/shm/p1-reranker/e11/extra_scored*.jsonl") for l in open(fn)):
        EXr.setdefault(r["page_id"], {})[r["system"]] = r
    G["EX"] = EXr
    G["XL"] = {x: {json.loads(l)["page_id"]: json.loads(l).get("lmx", "") for l in open(f"/dev/shm/p1-reranker/e11/lmx.{x}.jsonl")} for x in EXTRA}
    with Pool(48) as p:
        rows = [r for rs in p.map(line_rows, sorted(G["CANDS"]), chunksize=4) for r in rs]
    DF = pd.DataFrame(rows).sort_values(["page_id", "k"], kind="stable").reset_index(drop=True)
    DF["gid"] = DF.groupby("page_id", sort=False).ngroup()
    if os.environ.get("E11_FEATURES_ONLY"):
        DF.to_pickle(os.environ["E11_FEATURES_ONLY"]); print("features only", DF.shape); sys.exit(0)
    DF.to_pickle(f"{PROJ}/results/features/pool7{TAG}.tuning.pkl")
    b = e10.base_fn(DF, DF["system"].iloc[0])
    print("pool", EXTRA, DF.shape, "medoid", round(ned(b["medoid"]), 4), "oracle", round(ned(b["oracle"]), 4), flush=True)
    cols = feat_cols(DF, drop=("rank",))
    cvexp.run(f"{PROJ}/results/e11{TAG}", DF, None, cols, "medoid", e10.base_fn, prereg="PREREG/20261201T0312Z-e11-seven-system-pool.md", nw=int(os.environ.get("NW", 64)))
