"""Per-hypothesis features for the learned reranker. No truth is used for any feature: ed and ng are kept only as labels.
np (notation size of the hypothesis, from the scorer's AnnScore of the prediction alone) and ok (conversion succeeded) are
properties of the hypothesis and are used as features.
Usage: features.py <system> [<system> ...]   -> results/features/<system>.pkl (pandas DataFrame, one row per hypothesis)"""
import os, re, sys, math
from collections import Counter
import numpy as np, pandas as pd
from rapidfuzz.distance import Levenshtein
sys.path.insert(0, os.path.dirname(__file__))
from common import load_system, manifest, has_tuplet, samebars_pick, SYSTEMS, PROJ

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


def line_rows(sysname, pid, hs, song, tup):
    n = len(hs)
    lp = np.array([h["logp"] for h in hs], float)
    post = np.exp(lp - lp.max()); post /= post.sum()
    ent = float(-(post * np.log(post + 1e-12)).sum())
    # token Levenshtein between hypotheses (normalised by the longer length)
    D = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            a, b = hs[i]["tokens"], hs[j]["tokens"]
            D[i, j] = D[j, i] = Levenshtein.distance(a, b) / max(1, len(a), len(b))
    off = ~np.eye(n, dtype=bool)
    mean_d = (D * off).sum(1) / max(1, n - 1)
    w = post[None, :] * off
    mbr = (D * w).sum(1) / np.maximum(w.sum(1), 1e-12)  # expected distance to the others under the beam posterior
    # bar-level agreement among hypotheses with the same bar count
    hb = [split_bars(h["tokens"]) for h in hs]
    bar_agree, bar_unique = [], []
    for i in range(n):
        peers = [j for j in range(n) if j != i and len(hb[j]) == len(hb[i])]
        if not peers or not hb[i]:
            bar_agree.append(-1.0); bar_unique.append(-1.0); continue
        ag = [sum(hb[j][b] == hb[i][b] for j in peers) / len(peers) for b in range(len(hb[i]))]
        bar_agree.append(float(np.mean(ag))); bar_unique.append(float(np.mean([a == 0 for a in ag])))
    sb = samebars_pick(hs)
    st = max(hs, key=lambda h: (h["valid"], h["logp"]))
    nb = [len(h["bars"]) for h in hs]
    mode_nb = Counter(nb).most_common(1)[0][0]
    valids = [h["valid"] for h in hs]
    rows = []
    for i, h in enumerate(hs):
        r = dict(system=sysname, page_id=pid, song=song, k=h["k"], tup=int(tup), ed=h["ed"], ng=h["ng"], np_=h["np"])
        r.update(rank=i, logp=h["logp"], logp_norm=h["logp"] / max(1, h["n_tokens"]), dlogp=h["logp"] - lp[0], post=post[i],
                 n_tokens=h["n_tokens"], d_ntok=h["n_tokens"] - hs[0]["n_tokens"], finished=int(bool(h["finished"])),
                 ok=int(bool(h["ok"])), npred=h["np"], d_npred=h["np"] - hs[0]["np"],
                 r_npred=h["np"] / max(1.0, float(np.median([x["np"] for x in hs]))))
        bf = bar_feats(h)
        r.update(bf)
        r.update(d_nbars_top1=bf["nbars"] - nb[0], d_nbars_mode=bf["nbars"] - mode_nb, d_valid_max=h["valid"] - max(valids),
                 d_valid_top1=h["valid"] - valids[0], valid_rank=sum(v > h["valid"] for v in valids),
                 is_samebars=int(h is sb), is_strict=int(h is st))
        r.update(tokd_mean=mean_d[i], tokd_mbr=mbr[i], tokd_top1=D[i, 0], tokd_min=(D[i][off[i]].min() if n > 1 else 0.0),
                 mbr_rank=int((mbr < mbr[i]).sum()), bar_agree=bar_agree[i], bar_unique=bar_unique[i])
        r.update(L_ntok=hs[0]["n_tokens"], L_logp_top1=lp[0], L_logp_spread=lp[0] - lp[-1], L_entropy=ent,
                 L_n_nbars=len(set(nb)), L_valid_max=max(valids), L_valid_mean=float(np.mean(valids)),
                 L_tokd_mean=float(D[off].mean()) if n > 1 else 0.0, L_nhyp=n)
        ts_ = tok_stats(h["tokens"])
        for k_, v in zip(TOKSTATS, ts_):
            r["c_" + k_] = v
        rows.append(r)
    # relative token statistics: minus top-1 and minus line median
    C = np.array([[r["c_" + k_] for k_ in TOKSTATS] for r in rows], float)
    med = np.median(C, 0)
    for i, r in enumerate(rows):
        for j, k_ in enumerate(TOKSTATS):
            r["dt_" + k_] = C[i, j] - C[0, j]
            r["dm_" + k_] = C[i, j] - med[j]
    return rows


def build(sysname):
    st = SYSTEMS[sysname][0]
    by = load_system(sysname)
    man = manifest(st)
    tup = has_tuplet(st)
    rows = []
    for pid in sorted(by):
        rows += line_rows(sysname, pid, by[pid], man[pid]["song"], tup[pid])
    df = pd.DataFrame(rows)
    os.makedirs(f"{PROJ}/results/features", exist_ok=True)
    df.to_pickle(f"{PROJ}/results/features/{sysname}.pkl")
    return sysname, len(df)


if __name__ == "__main__":
    from multiprocessing import Pool
    names = sys.argv[1:] or list(SYSTEMS)
    for st in set(SYSTEMS[n][0] for n in names):
        has_tuplet(st)  # cache flags once before forking
    with Pool(min(len(names), 16)) as p:
        for r in p.imap_unordered(build, names):
            print(*r, flush=True)
