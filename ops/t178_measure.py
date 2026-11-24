"""T178 stage 2: measure leak-rule candidates. No threshold or code of train/ or firewall/ is changed.
Needs tmp/t178/prep.pkl (ops/t178_prepare.py). Writes tmp/t178/measure.json and prints tables.

Rule on one (query q, entry e): s = |q & e|, m = min(|q|,|e|), E = |e|. Flag iff m >= 20 and s/m >= thr, with
  base      thr = 0.25
  min<k>    also s >= k
  scale<k>  thr = max(0.25, k / E)
  minlen<M> base but m >= M (MIN_GRAMS raised)
A query is flagged if any entry flags it."""
import json, pickle, random, sys
from collections import defaultdict
from math import comb
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.keys import SYM_N  # noqa: E402

T = ROOT / "tmp/t178"
RULES = {"base0.25": ("base", 0)}
for k in (6, 8, 9, 10, 11, 12, 15, 20): RULES[f"min{k}"] = ("min", k)
for k in (8, 10, 12, 15, 20): RULES[f"scale{k}"] = ("scale", k)
for k in (30, 40, 50): RULES[f"minlen{k}"] = ("minlen", k)

def fires(rule, s, nq, ne):
    kind, k = RULES[rule]
    m = min(nq, ne)
    if m < (k if kind == "minlen" else 20): return False
    if kind == "min": return s / m >= 0.25 and s >= k
    if kind == "scale": return s / m >= max(0.25, k / ne)
    return s / m >= 0.25

def cp_upper(x, n, alpha=0.05):
    """one-sided Clopper-Pearson upper bound at 1-alpha for x events of n (bisection)."""
    if n == 0: return float("nan")
    if x >= n: return 1.0
    lo, hi = x / n, 1.0
    for _ in range(60):
        p = (lo + hi) / 2
        cdf = sum(comb(n, i) * p**i * (1 - p)**(n - i) for i in range(x + 1))
        lo, hi = (p, hi) if cdf > alpha else (lo, p)
    return (lo + hi) / 2

def hits(q, index, sizes, exclude):
    """{entry: shared} for entries sharing >= 1 gram, excluding keys for which exclude(key) is true."""
    c = defaultdict(int)
    for g in q:
        for e in index.get(g, ()): c[e] += 1
    return {e: s for e, s in c.items() if not exclude(e)}

def flagged(rule, nq, h, sizes):
    return any(fires(rule, s, nq, sizes[e]) for e, s in h.items())

def main():
    prep = pickle.load(open(T / "prep.pkl", "rb"))
    raw = json.loads((ROOT / "data/firewall/eval_grams.json").read_text())
    ent = {k: {tuple(g) for g in v["grams"]} for k, v in raw.items()}
    sizes = {k: len(v) for k, v in ent.items()}
    index = defaultdict(list)
    for k, v in ent.items():
        for g in v: index[g].append(k)
    old_keys = {k for k in ent if not k.endswith("-calib/" + k.split("/")[1]) and "calib" not in k.split("/")[0]}
    out = {"n_entries": len(ent), "rules": list(RULES)}
    # ---- positives: real OMR output vs own answer; page caught if any tool caught (calibrate_sym definition)
    pages = defaultdict(list)
    unparsed = 0
    for tool, s, page, g, err in prep["preds"]:
        if g is None: unparsed += 1; continue
        g = {tuple(x) for x in g}
        own = ent[f"{s}/{page}"]
        pages[(s, page)].append((len(g), len(own), len(g & own)))
    out["unparsed"] = unparsed
    pos = {}
    for r in RULES:
        by = defaultdict(lambda: [0, 0])
        for (s, p), tl in pages.items():
            meas = [t for t in tl if min(t[0], t[1]) >= 20]
            if not meas: continue
            c = any(fires(r, sh, nq, ne) for nq, ne, sh in meas)
            size = "small" if tl[0][1] < 50 else "large"
            for key in (s, "ALL", "printed" if s != "musicorpus-test" else "hand", f"ALL_{size}"):
                by[key][0] += 1; by[key][1] += (not c)
        pos[r] = {k: {"n": n, "missed": x, "far": round(x / n, 4), "up95": round(cp_upper(x, n), 4)} for k, (n, x) in by.items()}
    out["pos_real_pages"] = pos
    # tool-level (per prediction) counts for the reproduction note
    # ---- negatives N1: each prediction vs entries of a different set (calibrate_sym definition), whole file
    neg1 = {r: {"n": 0, "flag": 0, "small": [0, 0], "large": [0, 0]} for r in RULES}
    neg1_old = {r: {"n": 0, "flag": 0} for r in RULES}
    for tool, s, page, g, err in prep["preds"]:
        if g is None: continue
        g = {tuple(x) for x in g}
        own = ent[f"{s}/{page}"]
        if min(len(g), len(own)) < 20: continue
        h = hits(g, index, sizes, lambda e: e.startswith(s + "/"))
        for r in RULES:
            f = flagged(r, len(g), h, sizes)
            f_old = flagged(r, len(g), {e: v for e, v in h.items() if e in old_keys}, sizes)
            b = neg1[r]; b["n"] += 1; b["flag"] += f
            sz = "small" if len(g) < 50 else "large"
            b[sz][0] += 1; b[sz][1] += f
            neg1_old[r]["n"] += 1; neg1_old[r]["flag"] += f_old
    out["neg_pred_full"] = neg1; out["neg_pred_4sets"] = neg1_old
    # ---- negatives N2: clean OLiMPiC tuning lines (>= 20 grams) vs all entries, own entry and same-song entries out
    cal = {}
    for l in (ROOT / "data/calibration/olimpic-scanned-calib/manifest.jsonl").read_text().splitlines():
        d = json.loads(l); cal[d["page_id"]] = d["source_filename"].split("/")[1]
    tun = [d["page_id"] for d in map(json.loads, (ROOT / "data/eval/olimpic-scanned/manifest.jsonl").read_text().splitlines()) if d["tier"] == "tuning"]
    song_of = {f"olimpic-scanned-calib/{p}": s for p, s in cal.items()}
    lines = [f"olimpic-scanned-calib/{p}" for p in tun if sizes.get(f"olimpic-scanned-calib/{p}", 0) >= 20]
    out["n_clean_lines"] = len(lines)
    neg2 = {r: {"flag_small": 0, "n_small": 0, "flag_large": 0, "n_large": 0, "flag_all": 0, "match_entry_small": 0, "match_entry_large": 0} for r in RULES}
    flags_detail = {}
    for k in lines:
        q = ent[k]; sg = song_of[k]
        h = hits(q, index, sizes, lambda e: e == k or song_of.get(e) == sg)
        sz = "small" if len(q) < 50 else "large"
        for r in RULES:
            f = flagged(r, len(q), h, sizes)
            b = neg2[r]; b[f"n_{sz}"] += 1; b[f"flag_{sz}"] += f; b["flag_all"] += f
            if f:
                es = [e for e, s in h.items() if fires(r, s, len(q), sizes[e])]
                b["match_entry_small"] += any(sizes[e] < 50 for e in es); b["match_entry_large"] += any(sizes[e] >= 50 for e in es)
    for r in RULES:
        for sz in ("small", "large"):
            b = neg2[r]; b[f"up95_{sz}"] = round(cp_upper(b[f"flag_{sz}"], b[f"n_{sz}"]), 4) if b[f"n_{sz}"] else None
    out["neg_clean_olimpic"] = neg2
    # also the T176 variant (own entry only out)
    neg2b = {r: 0 for r in RULES}
    for k in lines:
        h = hits(ent[k], index, sizes, lambda e: e == k)
        for r in RULES: neg2b[r] += flagged(r, len(ent[k]), h, sizes)
    out["neg_clean_olimpic_own_only_out"] = neg2b
    # ---- positives P2: planted noisy copies of 300 clean OLiMPiC systems vs their own clean entry
    pl = {r: defaultdict(lambda: [0, 0]) for r in RULES}
    for key, lns in prep["planted_lines"].items():
        own = ent[f"olimpic-scanned-calib/{key}"]; sz = "small" if len(own) < 50 else "large"
        for seed in range(3):
            for rate in (0.05, 0.10, 0.20):
                rnd = random.Random(f"{key}|{seed}|{rate}")
                nl = []
                for ln in lns:
                    new = []
                    for p in ln:
                        if rnd.random() < rate:
                            c = rnd.choice(("sub", "del", "ins"))
                            if c == "sub": new.append(p + rnd.choice([-2, -1, 1, 2]))
                            elif c == "ins": new += [p, p + rnd.choice([-5, -3, -2, 2, 3, 5])]
                        else: new.append(p)
                    nl.append(new)
                g = set()
                for ln in nl:
                    iv = [b - a for a, b in zip(ln, ln[1:])]
                    g |= {tuple(iv[i:i + SYM_N]) for i in range(len(iv) - SYM_N + 1)}
                sh = len(g & own)
                for r in RULES:
                    c = fires(r, sh, len(g), len(own))
                    for kk in (f"{int(rate*100)}%", f"{int(rate*100)}%_{sz}"):
                        pl[r][kk][0] += 1; pl[r][kk][1] += (not c)
    out["pos_planted_olimpic"] = {r: {k: {"n": n, "missed": x, "far": round(x / n, 4), "up95": round(cp_upper(x, n), 4)} for k, (n, x) in v.items()}
                                  for r, v in pl.items()}
    out["planted_sources"] = len(prep["planted_lines"])
    (T / "measure.json").write_text(json.dumps(out, indent=1))
    print("done")

if __name__ == "__main__":
    main()
