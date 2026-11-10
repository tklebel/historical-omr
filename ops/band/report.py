# Full-set tables from tmp/band/full/*.jsonl (made by full.py). Prints everything the review document pastes.
import json, collections, statistics
from pathlib import Path
F = Path("tmp/band/full")
L = lambda n: [json.loads(l) for l in (F / f"{n}.jsonl").read_text().splitlines()]
gt = L("GT"); GTc = collections.Counter()
for r in gt: GTc.update(r["classes"])
G = sum(GTc.values())
models = ["oracle.lmx", "zeus.lenient"] + [f"smt.s{s}" for s in range(3)] + [f"vlm7b.s{s}" for s in range(3)]
D = {m: L(m) for m in models}
assert all(r["gt_numsyms"] for m in models for r in D[m]) and sum(r["gt_numsyms"] for r in D["zeus.lenient"]) == G
orc = collections.Counter()
for r in D["oracle.lmx"]: orc.update(r["classes"])
inexp = sorted((k for k in GTc if GTc[k] and not orc[k]), key=lambda k: -GTc[k])
print(f"GT symbols {G}; classes with GT>0 and oracle 0: {len(inexp)}; their GT symbols: {sum(GTc[k] for k in inexp)} = {sum(GTc[k] for k in inexp)/G:.4%}")
for k in inexp: print(f"   {k:28s}{GTc[k]:8d}")
print(f"oracle classes total {sum(orc.values())}; GT minus oracle (all classes) {G-sum(orc.values())} = {(G-sum(orc.values()))/G:.4%}")
inex_share = sum(GTc[k] for k in inexp) / G

def agg(m):
    c = collections.Counter(); o = collections.Counter()
    for r in D[m]: c.update(r["classes"]); o.update(r["ops"])
    return c, o
A = {m: agg(m) for m in models}
print("\n## Per-class symbols (full 1,396 lines); SMT and 7B = mean of seeds 0,1,2; ratio = model / GT")
def mean(prefix, k): return statistics.mean(A[f"{prefix}.s{s}"][0][k] for s in range(3))
print(f"{'class':32s}{'GT':>8s}{'oracle':>8s}{'O/GT':>7s}{'Zeus':>8s}{'Z/GT':>7s}{'SMT':>9s}{'S/GT':>7s}{'7B':>9s}{'7B/GT':>7s}")
rows = sorted(GTc, key=lambda k: -GTc[k]) + [k for k in set().union(*[A[m][0] for m in models]) if k not in GTc]
for k in rows + ["TOTAL"]:
    g = G if k == "TOTAL" else GTc[k]
    f = (lambda c: sum(c.values())) if k == "TOTAL" else (lambda c: c[k])
    o, z = f(A["oracle.lmx"][0]), f(A["zeus.lenient"][0])
    s = statistics.mean(f(A[f"smt.s{i}"][0]) for i in range(3)); v = statistics.mean(f(A[f"vlm7b.s{i}"][0]) for i in range(3))
    d = lambda x: x / g if g else float("nan")
    print(f"{k:32s}{g:8d}{o:8d}{d(o):7.3f}{z:8d}{d(z):7.3f}{s:9.0f}{d(s):7.3f}{v:9.0f}{d(v):7.3f}")

print("\n## Per model and seed: ratio = predicted/GT symbols, and alignment ops as share of GT symbols (missing = pred lacks it, extra = pred has too much, edit = substitution)")
print(f"{'model':14s}{'ratio':>8s}{'missing':>9s}{'extra':>8s}{'edit':>8s}{'ED/GT':>8s}{'NED':>8s}")
S = {}
for m in models:
    p = sum(r["pred_syms"] for r in D[m]); o = A[m][1]; ed = sum(r["ed"] for r in D[m]); n = sum(r["numsyms"] for r in D[m])
    S[m] = dict(ratio=p / G, missing=o["missing"] / G, extra=o["extra"] / G, edit=o["edit"] / G)
    print(f"{m:14s}{p/G:8.4f}{o['missing']/G:9.4%}{o['extra']/G:8.2%}{o['edit']/G:8.2%}{ed/G:8.2%}{ed/n:8.4f}")
    assert o["missing"] + o["extra"] + o["edit"] == ed
for pre in ("smt", "vlm7b"):
    print(f"{pre+' pooled':14s}" + "".join(f"{statistics.mean(S[f'{pre}.s{s}'][k] for s in range(3)):>9.4f}" if k == "ratio" else f"{statistics.mean(S[f'{pre}.s{s}'][k] for s in range(3)):9.2%}" for k in ("ratio", "missing", "extra", "edit")))
print("\n## Missing and extra by operation (share of GT symbols), models side by side; SMT and 7B pooled over seeds; top 12 per kind")
for kd in ("missing", "extra"):
    tot = {}
    for lab, ms in (("oracle", ["oracle.lmx"]), ("zeus", ["zeus.lenient"]), ("smt", [f"smt.s{s}" for s in range(3)]), ("7b", [f"vlm7b.s{s}" for s in range(3)])):
        c = collections.Counter()
        for m in ms:
            for r in D[m]:
                for k, v in r["opnames"].items():
                    if k.startswith(kd + "|"): c[k.split("|")[1]] += v / len(ms)
        tot[lab] = c
    names = sorted(set().union(*tot.values()), key=lambda n: -tot["smt"][n] - tot["zeus"][n] - tot["oracle"][n])[:12]
    print(f"-- {kd}\n{'op':26s}" + "".join(f"{l:>9s}" for l in tot))
    for n in names: print(f"{n:26s}" + "".join(f"{tot[l][n]/G:9.3%}" for l in tot))
    print(f"{'(all ops of kind)':26s}" + "".join(f"{sum(tot[l].values())/G:9.3%}" for l in tot))

lo, hi = 0.97, 1.03; orr = S["oracle.lmx"]["ratio"]; mb = inex_share + 0.03; eb = 0.03
print(f"\n## Pass/fail. Oracle LMX ratio {orr:.4f}, oracle missing {S['oracle.lmx']['missing']:.2%}, oracle extra {S['oracle.lmx']['extra']:.2%}; inexpressible {inex_share:.2%}")
print(f"(1) ratio in [{lo},{hi}]; (2) ratio/{orr:.4f} in [{lo},{hi}]; (3) PROPOSAL missing <= {mb:.2%} (inexpressible + 3 points) and extra <= {eb:.0%}")
print(f"{'model':14s}{'ratio':>8s}{'(1)':>6s}{'ratio/orc':>10s}{'(2)':>6s}{'missing':>9s}{'extra':>8s}{'(3)':>6s}")
PF = lambda b: "pass" if b else "FAIL"
for m in models:
    s = S[m]; r2 = s["ratio"] / orr
    print(f"{m:14s}{s['ratio']:8.4f}{PF(lo<=s['ratio']<=hi):>6s}{r2:10.4f}{PF(lo<=r2<=hi):>6s}{s['missing']:9.2%}{s['extra']:8.2%}{PF(s['missing']<=mb and s['extra']<=eb):>6s}")
for pre in ("smt", "vlm7b"):
    ok = [all(c(S[f"{pre}.s{s}"]) for s in range(3)) for c in (lambda x: lo <= x["ratio"] <= hi, lambda x: lo <= x["ratio"] / orr <= hi, lambda x: x["missing"] <= mb and x["extra"] <= eb)]
    print(f"{pre+' (all 3 seeds)':14s}  option 1 {PF(ok[0])}, option 2 {PF(ok[1])}, option 3 {PF(ok[2])}")

print("\n## Notes per seed: notehead/duration symbols (one per note or rest) over GT, and the note-level and measure-level ops, as share of GT symbols")
print(f"{'model':14s}{'notehead/GT':>12s}{'pitch/GT':>10s}{'noteins':>9s}{'notedel':>9s}{'insbar':>8s}{'delbar':>8s}")
for m in models:
    c = A[m][0]; n = collections.Counter()
    for r in D[m]:
        for k, v in r["opnames"].items(): n[k.split("|")[1]] += v
    print(f"{m:14s}{c['note: notehead/duration']/GTc['note: notehead/duration']:12.4f}{c['note: pitches (+accidental)']/GTc['note: pitches (+accidental)']:10.4f}"
          f"{n['noteins']/G:9.2%}{n['notedel']/G:9.2%}{n['insbar']/G:8.2%}{n['delbar']/G:8.2%}")
