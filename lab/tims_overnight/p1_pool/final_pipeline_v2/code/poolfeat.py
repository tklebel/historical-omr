"""E17/E18 COPY of the frozen feature code (results/final_pipeline/code/poolfeat.py); only change: forced-score features loop over
MODELS (the five scoring models) instead of BEAMS (the pool systems, which can include pseudo-systems). Original docstring:
FROZEN feature code of the P1 final pipeline (E14 / E11c). Function bodies are verbatim copies (extracted with ast) of
scripts/features.py (tok_stats, bar_feats, split_bars), scripts/common.py (samebars_pick) and scripts/e12.py (line_rows).
Globals G, EXTRA, ORDER are filled by run_pipeline.py before line_rows is called (forked workers inherit them)."""
import os, sys, re
from collections import Counter
import numpy as np
from rapidfuzz.distance import Levenshtein
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sel_common import expected, validity
G = {}
EXTRA = []
ORDER = []
PITCH = re.compile(r"^[A-G](#|b|##|bb)?-?\d+$")

TUP = re.compile(r"^(\d+)in(\d+)$")

DURS = ["whole", "half", "quarter", "eighth", "16th", "32nd", "64th"]

SIMPLE = {"chord": "chord", "rest": "rest", "rest:measure": "rest_measure", "tuplet:start": "tup_start", "tuplet:stop": "tup_stop",
          "dot": "dot", "tied:start": "tie_start", "tied:stop": "tie_stop", "slur:start": "slur_start", "slur:stop": "slur_stop",
          "beam:begin": "beam_begin", "beam:end": "beam_end", "backup": "backup", "forward": "forward", "staff:1": "staff1",
          "staff:2": "staff2", "grace": "grace", "time": "time", "measure": "measure", "staccato": "staccato", "sharp": "acc",
          "flat": "acc", "natural": "acc", "double-sharp": "acc", "flat-flat": "acc", "print-object:no": "hidden",
          "arpeggiate": "arpeggiate", "stem:up": "stem_up", "stem:down": "stem_down", "beam:backward-hook": "hook",
          "beam:forward-hook": "hook", "fermata": "fermata", "accent": "accent"}

TOKSTATS = ["pitch", "tupratio", "t3in2", "t6in4", "tother", "voices"] + DURS + sorted(set(SIMPLE.values()))

def tok_stats(toks):
    c = Counter()
    voices = set()
    for t in toks:
        if PITCH.match(t):
            c["pitch"] += 1
        elif t in DURS:
            c[t] += 1
        elif t in SIMPLE:
            c[SIMPLE[t]] += 1
        elif t.startswith("voice:"):
            voices.add(t)
        else:
            m = TUP.match(t)
            if m:
                c["tupratio"] += 1
                c["t3in2" if t == "3in2" else "t6in4" if t == "6in4" else "tother"] += 1
            elif t.startswith("tremolo"):
                c["tremolo"] += 1
    c["voices"] = len(voices)
    return [c.get(k, 0) for k in TOKSTATS]

def bar_feats(h):
    """Bar-length features from the scorer's bar table (staff lengths per bar, time-signature bar length or None)."""
    bars, ts, E = h["bars"], h["ts"], h["E"]
    n = len(bars)
    too_long = too_short = disagree = 0
    absdev = maxdev = 0.0
    for i, (b, t) in enumerate(zip(bars, ts)):
        if len(set(b)) > 1:
            disagree += 1
        e = t if t is not None else E
        if e is None:
            continue
        devs = [x - e for x in b]
        if i == 0 and len(set(b)) == 1 and b[0] < e:  # pickup allowed
            continue
        d = max(devs, key=abs)
        absdev += sum(abs(x) for x in devs); maxdev = max(maxdev, abs(d))
        if any(x > 1e-3 for x in devs):
            too_long += 1
        elif any(x < -1e-3 for x in devs):
            too_short += 1
    has_ts = int(any(t is not None for t in ts))
    return dict(nbars=n, valid=h["valid"], n_invalid=round((1 - h["valid"]) * n) if n else 0, too_long=too_long,
                too_short=too_short, staff_disagree=disagree, absdev=absdev, maxdev=maxdev, has_ts=has_ts,
                E=(E if E is not None else -1.0))

def split_bars(toks):
    bars, cur = [], []
    for t in toks:
        if t == "measure" and cur:
            bars.append(" ".join(cur)); cur = []
        cur.append(t)
    if cur:
        bars.append(" ".join(cur))
    return bars

def samebars_pick(hs):
    t = hs[0]
    sb = [h for h in hs if len(h["bars"]) == len(t["bars"])]
    return max(sb, key=lambda h: (h["valid"], h["logp"]))

BEAMS = ["rc_s0", "rc_s1", "rc_s2", "mv_s0", "mv_s1"]
MODELS = ["rc_s0", "rc_s1", "rc_s2", "mv_s0", "mv_s1"]

BIG = 1e4

def line_rows(pid):
    cands = G["CANDS"][pid]; SYS = G["SYS"]; n0 = len(cands)
    info = [dict() for _ in range(n0 + len(EXTRA))]; hyp = [None] * (n0 + len(EXTRA)); allh = []
    for s in BEAMS:
        hs = SYS[s][pid]; sb = samebars_pick(hs)
        for h in hs:
            gi = cands.index(h["lmx"]); hyp[gi] = hyp[gi] or h
            info[gi][s] = (h["rank"], h["logp"] - hs[0]["logp"], int(h["rank"] == 0), int(h is sb), h["logp"] / max(1, h["n_tokens"]))
            allh.append(h)
    for e, x in enumerate(EXTRA):
        r = G["EX"][pid][x]; hyp[n0 + e] = r; info[n0 + e][x] = (0, np.nan, 1, 1, np.nan); allh.append(r)
    nx = len(EXTRA); n = n0 + nx; hyp = hyp[:n]; info = info[:n]
    xi = [G["DXORDER"].index(x) for x in EXTRA]
    E = expected(allh)
    D = np.zeros((n, n))
    D[:n0, :n0] = [[BIG if v is None else v for v in row] for row in G["D"][pid]]
    X = G["DX"][pid]
    for e in range(nx):
        D[n0 + e, :n0] = [BIG if v is None else v for v in X["De"][xi[e]]]; D[:n0, n0 + e] = [BIG if v is None else v for v in X["Die"][xi[e]]]
    for a in range(nx):
        for b in range(nx):
            if a != b:
                v = X["Dxx"][xi[a]][xi[b]]; D[n0 + a, n0 + b] = BIG if v is None else v
    S = (D + D.T) / 2; off = ~np.eye(n, dtype=bool)
    sbi = {s: cands.index(samebars_pick(SYS[s][pid])["lmx"]) for s in BEAMS}; sbi.update({x: n0 + e for e, x in enumerate(EXTRA)})
    anch = [sbi[a] for a in ORDER]
    toks = [c.split() for c in cands] + [G["XL"].get((x, pid), "").split() for x in EXTRA]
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
        r = dict(system=f"pool{5 + nx}.{G['st']}", page_id=pid, song=G["man"][pid]["song"], k=i, tup=int(G["tup"][pid]), ed=h["ed"], ng=h["ng"], np_=h["np"])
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
        for m in MODELS:
            a = G["FS"][m][pid][i] if i < n0 else G["FSX"][m][pid][G["FSXORDER"].index(EXTRA[i - n0])]
            r.update({f"f_sum_{m}": float(a.sum()), f"f_mean_{m}": float(a.mean()), f"f_min_{m}": float(a.min()), f"f_low_{m}": int((a < np.log(0.5)).sum())})
            ens += float(a.sum())
        r["f_ens"] = ens; fe[i] = ens
        rows.append(r)
    C = np.array([[r["c_" + kk] for kk in TOKSTATS] for r in rows], float); mdn = np.median(C, 0)
    for i, r in enumerate(rows):
        for j, kk in enumerate(TOKSTATS): r["dm_" + kk] = C[i, j] - mdn[j]
    for key in [f"f_sum_{m}" for m in MODELS] + [f"f_mean_{m}" for m in MODELS] + ["f_ens"]:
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
