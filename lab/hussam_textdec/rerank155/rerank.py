"""Re-rank beam n-best candidates and report pooled OMR-NED (sum ed / sum (gt + pred numsyms), as harness._ned).
usage: rerank.py <run tag a1|a3> [K]   (cwd /data/nfs/hussam/textdec/code142; reads ../rerank/{nbest,scored}; writes ../rerank/results/)
Score of a candidate h:  logp/len^a + lam * lm_logp/len^a + mu * barvalid   (a = 0 or 1, same for both terms)
barvalid = share of bars whose every staff length equals the bar length of the time signature in force (else the line's most common
agreeing non-first bar length over all candidates); a shorter, staff-agreeing first bar counts as a pickup. This is the #53 rule
(exp/53-barsum results/hack53_barsum/roundc/scripts/sel_common.py, validity() and expected()), reimplemented here.
Weights are chosen on one half of the lines (md5(page_id) parity) and reported on the other half, both ways."""
import hashlib, json, os, random, sys
from collections import Counter, defaultdict
from pathlib import Path

R = Path("/data/nfs/hussam/textdec/rerank")
tag = sys.argv[1]
K = int(sys.argv[2]) if len(sys.argv) > 2 else 8
man = [r for r in map(json.loads, open("data/eval/olimpic-scanned/manifest.jsonl")) if r["tier"] == "tuning"]
assert len(man) == 1396
PIDS = [r["page_id"] for r in man]
TUP = {r["page_id"]: "<time-modification" in open(r["gt"], encoding="utf-8").read() for r in man}
SONG = {r["page_id"]: r.get("song") or r["page_id"] for r in man}
HALF = {p: int(hashlib.md5(p.encode()).hexdigest(), 16) % 2 for p in PIDS}   # 0 = half A, 1 = half B

sc = {}
for l in open(R / "scored" / f"{tag}.all.jsonl"):
    r = json.loads(l)
    sc[(r["page_id"], r["lmx_sha"])] = r
sha = lambda s: hashlib.sha1(s.encode()).hexdigest()[:16]
greedy = {json.loads(l)["page_id"]: json.loads(l)["lmx"] for l in open(f"../runs/pretrain.{tag}.s0/pred/olimpic-scanned.tuning.jsonl")}
nb = {}
for f in sorted((R / "nbest").glob(os.environ.get("NBEST_GLOB", f"{tag}.beam{K}.s*.jsonl"))):
    for l in open(f):
        r = json.loads(l)
        nb[r["page_id"]] = r
b1 = {}
f1 = R / "nbest" / f"{tag}.beam1.jsonl"
if f1.exists():
    for l in open(f1):
        r = json.loads(l)
        b1[r["page_id"]] = r["hyps"][0]["lmx"]
import os
if os.environ.get("PARTIAL"):   # test mode: only the lines present in the n-best files; nothing exported
    PIDS = [p for p in PIDS if p in nb]
else:
    assert set(nb) == set(PIDS), (len(nb), "lines in n-best")


def expected(hs):
    c = Counter()
    for h in hs:
        for i, b in enumerate(h["bars"]):
            if i and len(set(b)) == 1:
                c[b[0]] += 1
    return c.most_common(1)[0][0] if c else None


def validity(h, E):
    if not h["ok"] or not h["bars"]:
        return 0.0
    good = 0
    for i, (b, t) in enumerate(zip(h["bars"], h["ts"])):
        e = t if t is not None else E
        if e is None:
            continue
        if all(abs(x - e) < 1e-3 for x in b) or (i == 0 and len(set(b)) == 1 and b[0] < e):
            good += 1
    return good / len(h["bars"])


# per line: candidate list with features and true (ed, ns)
C = {}
for p in PIDS:
    hs = []
    for h in nb[p]["hyps"][:K]:
        s = sc[(p, sha(h["lmx"]))]
        hs.append({"lmx": h["lmx"], "logp": h["logp"], "lm": h["lm_logp"], "n": max(1, h["n_tok"]), "fin": h["finished"],
                   "ok": s["ok"], "bars": s["bars"], "ts": s["ts"], "ed": s["ed"], "ns": s["ng"] + s["np"]})
    E = expected(hs)
    for h in hs:
        h["valid"] = validity(h, E)
    C[p] = hs
G = {p: sc[(p, sha(greedy[p]))] for p in PIDS}
NG = len(PIDS)
G = {p: {"ed": g["ed"], "ns": g["ng"] + g["np"], "lmx": greedy[p]} for p, g in G.items()}
B1 = {p: (lambda s: {"ed": s["ed"], "ns": s["ng"] + s["np"], "lmx": b1[p]})(sc[(p, sha(b1[p]))]) for p in PIDS} if set(PIDS) <= set(b1) else None


def ned(sel, pids):
    e = sum(sel[p]["ed"] for p in pids); n = sum(sel[p]["ns"] for p in pids)
    return e / n if n else 0.0


def pick(w):
    lam, a, mu, same = w
    out = {}
    for p, hs in C.items():
        pool = [h for h in hs if len(h["bars"]) == len(hs[0]["bars"])] if same else hs
        out[p] = max(pool, key=lambda h: (h["logp"] + lam * h["lm"]) / h["n"] ** a + mu * h["valid"])
    return out


def colleague(same):
    """#53 frozen rule: highest validity (among same-bar-count as top-1 when same), ties by logp."""
    out = {}
    for p, hs in C.items():
        pool = [h for h in hs if len(h["bars"]) == len(hs[0]["bars"])] if same else hs
        out[p] = max(pool, key=lambda h: (h["valid"], h["logp"]))
    return out


LAMS = [0, 0.02, 0.05, 0.1, 0.2, 0.3, 0.5, 0.75, 1.0, 1.5, 2.0]
MUS = [0, 0.5, 1, 2, 5, 10, 1e4]
grids = {
    "lm": [(l, a, 0, False) for l in LAMS for a in (0, 1)],
    "lm+bar": [(l, a, m, s) for l in LAMS for a in (0, 1) for m in MUS for s in (False, True)],
    "bar(soft)": [(0, a, m, s) for a in (0, 1) for m in MUS for s in (False, True)],
    "lennorm": [(0, a, 0, False) for a in (0, 0.5, 1)],
}
cache = {}


def sel_of(w):
    if w not in cache:
        cache[w] = pick(w)
    return cache[w]


A = [p for p in PIDS if HALF[p] == 0]; Bh = [p for p in PIDS if HALF[p] == 1]
split = lambda pids: {"all": pids, "tuplet": [p for p in pids if TUP[p]], "other": [p for p in pids if not TUP[p]]}


def row(name, sel, pids=PIDS):
    d = {}
    for k, v in split(pids).items():
        d[k] = round(ned(sel, v), 4); d["n_" + k] = len(v)
    d["changed_vs_greedy"] = sum(sel[p]["lmx"] != G[p]["lmx"] for p in pids)
    return d


def boot(sel, base, pids, n=2000, seed=0):
    by = defaultdict(list)
    for p in pids:
        by[SONG[p]].append(p)
    units = list(by.values()); rnd = random.Random(seed); st = []
    for _ in range(n):
        s = [p for _ in units for p in units[rnd.randrange(len(units))]]
        st.append(ned(sel, s) - ned(base, s))
    st.sort()
    return [round(st[int(0.025 * n)], 4), round(st[int(0.975 * n)], 4)]


res = {"run": f"pretrain.{tag}.s0", "K": K, "n_half_A": len(A), "n_half_B": len(Bh), "full": {}, "halves": {}}
top1 = sel_of((0, 0, 0, False))
oracle = {p: min(hs, key=lambda h: (h["ed"] / max(1, h["ns"]), h["ed"])) for p, hs in C.items()}
oracle_g = {p: min(C[p] + [G[p]], key=lambda h: (h["ed"] / max(1, h["ns"]), h["ed"])) for p in PIDS}
fixed = {"greedy (stored)": G, f"beam{K} top-1": top1, f"beam{K} + #53 bar rule, same bar count": colleague(True),
         f"beam{K} + #53 bar rule, any bar count": colleague(False), f"oracle (best of {K} by true NED)": oracle,
         f"oracle (best of {K} + greedy)": oracle_g}
if B1:
    fixed = {"greedy (stored)": G, "beam1 (per line, unpadded)": B1, **{k: v for k, v in fixed.items() if k != "greedy (stored)"}}
for name, sel in fixed.items():
    res["full"][name] = row(name, sel)
    if "oracle" not in name and name != "greedy (stored)":
        res["full"][name]["ci95_diff_vs_greedy_all"] = boot(sel, G, PIDS)
        res["full"][name]["ci95_diff_vs_greedy_other"] = boot(sel, G, [p for p in PIDS if not TUP[p]])
# tuned variants: in-sample on all lines (reported, flagged), and cross-fitted halves
for g, ws in grids.items():
    wb = min(ws, key=lambda w: ned(sel_of(w), PIDS))
    r = row(g, sel_of(wb)); r["weights(lam,a,mu,samebars)"] = wb; r["NOTE"] = "weights tuned on these same 1,396 lines (in-sample)"
    res["full"][f"beam{K} + {g} [in-sample]"] = r
    cross = {}
    for tune, rep, lab in ((A, Bh, "tune A -> report B"), (Bh, A, "tune B -> report A")):
        w = min(ws, key=lambda w: ned(sel_of(w), tune))
        cross[lab] = {"weights": w, **row(g, sel_of(w), rep)}
    # cross-fitted full-set: each half scored with the weights tuned on the other half
    wA = cross["tune A -> report B"]["weights"]; wB = cross["tune B -> report A"]["weights"]
    cf = {p: (sel_of(wA)[p] if HALF[p] == 1 else sel_of(wB)[p]) for p in PIDS}
    cross["cross-fitted, all lines"] = row(g, cf)
    cross["cross-fitted, all lines"]["ci95_diff_vs_greedy_all"] = boot(cf, G, PIDS)
    cross["cross-fitted, all lines"]["ci95_diff_vs_greedy_other"] = boot(cf, G, [p for p in PIDS if not TUP[p]])
    res["halves"][g] = cross
for name, sel in {"greedy (stored)": G, f"beam{K} top-1": top1, f"beam{K} + #53 bar rule, same bar count": colleague(True)}.items():
    res["halves"].setdefault("untuned", {})[name] = {"half A": row(name, sel, A), "half B": row(name, sel, Bh)}
res["top1_differs_from_greedy"] = sum(top1[p]["lmx"] != G[p]["lmx"] for p in PIDS)
res["lines_hit_unfinished_top1"] = sum(not C[p][0]["fin"] for p in PIDS)
res["candidates_failed_conversion"] = sum(not h["ok"] for hs in C.values() for h in hs)
res["distinct_candidates_per_line"] = round(sum(len({h["lmx"] for h in hs}) for hs in C.values()) / NG, 2)
res["beam_sec_per_line"] = round(sum(nb[p]["sec"] for p in PIDS) / NG, 3)
EXPORT = {"top1": top1, "barsame": colleague(True)}
for g in ("lm", "lm+bar"):
    wA = res["halves"][g]["tune A -> report B"]["weights"]; wB = res["halves"][g]["tune B -> report A"]["weights"]
    EXPORT[g.replace("+", "")] = {p: (sel_of(wA)[p] if HALF[p] == 1 else sel_of(wB)[p]) for p in PIDS}
for v, sel in (EXPORT.items() if not os.environ.get("PARTIAL") else []):   # prediction files for the official convert_direct.py + score_cells.py check
    d = R / f"pretrain.{tag}.s0.beam{K}.{v}"
    (d / "pred").mkdir(parents=True, exist_ok=True)
    if not (d / "manifest.json").exists():
        (d / "manifest.json").symlink_to(f"../../runs/pretrain.{tag}.s0/manifest.json")
    with open(d / "pred" / "olimpic-scanned.tuning.jsonl", "w") as f:
        for p in PIDS:
            f.write(json.dumps({"page_id": p, "lmx": sel[p]["lmx"]}) + "\n")
    res.setdefault("exported", {})[v] = {"dir": str(d), "expected_all": round(ned(sel, PIDS), 4)}
out = R / "results"; out.mkdir(exist_ok=True)
(out / f"{tag}.beam{K}{'.partial' if os.environ.get('PARTIAL') else ''}.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
