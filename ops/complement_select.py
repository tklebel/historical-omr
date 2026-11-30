"""Selectors without training on OLiMPiC scanned tuning: per line pick one of musvit / roundC / homr by a rule, then pool the stored harness scores of the pick.
usage: python ops/complement_select.py <musvit.jsonl> <roundC.jsonl> <homr.jsonl>   (rows {"page_id","lmx"}; a line with no LMX = candidate with infinite violations)"""
import json, sys
import numpy as np
sys.path.insert(0, "ops")
import complement_oracle as C, lmx_rewards_145 as L
names = ["musvit", "roundC", "homr"]          # tie order: musvit first
lm = [{r["page_id"]: r["lmx"] for r in map(json.loads, open(p)) if "lmx" in r} for p in sys.argv[1:4]]
n = len(C.ids); INF = 10**6
chk = [[L.check(d[i]) if i in d else None for i in C.ids] for d in lm]
bar = np.array([[len(c["bar_sum"]) if c else INF for c in row] for row in chk])                       # 3 x n
pilot = np.array([[len(c["bar_sum"]) + len(c["tie_pitch"]) if c else INF for c in row] for row in chk])
def pick_min(score, cols):
    s = score[cols]; return np.array(cols)[s.argmin(0)]    # argmin: first column wins ties = musvit
def pooled_pick(j):
    ed = np.stack([C.M[k][0] for k in names]); ns = np.stack([C.M[k][1] for k in names]); r = np.arange(n)
    return ed[j, r], ns[j, r]
def dist(a, b):
    return np.array([L.ned_tok(lm[a][i].split(), lm[b][i].split()) if i in lm[a] and i in lm[b] else 1.0 for i in C.ids])
D = {(0, 1): dist(0, 1), (0, 2): dist(0, 2), (1, 2): dist(1, 2)}
sel = {"musvit alone": np.zeros(n, int)}
sel["(a) bar-sum, musvit|homr"] = pick_min(bar, [0, 2])
sel["(a) bar-sum, musvit|roundC"] = pick_min(bar, [0, 1])
sel["(a) bar-sum, all three"] = pick_min(bar, [0, 1, 2])
sel["(a') bar-sum+tie, musvit|homr"] = pick_min(pilot, [0, 2])
sel["(a') bar-sum+tie, all three"] = pick_min(pilot, [0, 1, 2])
# (b) as written: roundC and homr closer to each other than to musvit -> take the one of the two with fewer violations (tie roundC); else musvit
pair = D[(1, 2)] < np.minimum(D[(0, 1)], D[(0, 2)])
sel["(b) pair agree -> fewer violations of roundC|homr"] = np.where(pair, np.where(bar[2] < bar[1], 2, 1), 0)
# (b2) medoid of the three predictions (least summed distance to the others; ties musvit)
S = np.stack([D[(0, 1)] + D[(0, 2)], D[(0, 1)] + D[(1, 2)], D[(0, 2)] + D[(1, 2)]])
sel["(b2) medoid of three"] = S.argmin(0)
# (a+b) bar-sum first, medoid breaks ties among the least-violating
m = bar.min(0); sel["(a+b) fewest violations, medoid breaks ties"] = np.where(bar == m, S, np.inf).argmin(0)
print("lines with a bar-sum violation:", {k: int((bar[i] > 0).sum() - (bar[i] >= INF).sum()) for i, k in enumerate(names)}, "no LMX:", {k: int((bar[i] >= INF).sum()) for i, k in enumerate(names)})
print("(b) pair-agree lines:", int(pair.sum()))
print("\n| selector | " + " | ".join(C.SPLITS) + " | picks musvit/roundC/homr |\n|" + "---|" * (len(C.SPLITS) + 2))
for k, j in sel.items():
    e, s = pooled_pick(j)
    print(f"| {k} | " + " | ".join("%.4f" % C.pooled(e, s, m) for m in C.SPLITS.values()) + f" | {int((j==0).sum())}/{int((j==1).sum())}/{int((j==2).sum())} |")
# song-level paired bootstrap of (selector - musvit alone), pooled ratio of sums, 2000 resamples (seed 0)
songs = np.array([r["song"] for r in C.man]); us = np.unique(songs); rng = np.random.default_rng(0)
ix = [np.where(songs == s)[0] for s in us]; base = pooled_pick(sel["musvit alone"])
B = [rng.integers(0, len(us), len(us)) for _ in range(2000)]
def gain(e, s, b):
    rows = np.concatenate([ix[k] for k in b]); return (base[0][rows].sum() / base[1][rows].sum()) - (e[rows].sum() / s[rows].sum())
print("\ngain over musvit alone (positive is better), 95 percent song-bootstrap interval, %d songs:" % len(us))
for k in ["(a) bar-sum, musvit|homr", "(a) bar-sum, all three", "(b2) medoid of three", "(a+b) fewest violations, medoid breaks ties"]:
    e, s = pooled_pick(sel[k]); g = np.array([gain(e, s, b) for b in B])
    print(f"| {k} | {gain(e, s, np.arange(len(us))):.4f} | [{np.percentile(g, 2.5):.4f}, {np.percentile(g, 97.5):.4f}] |")
