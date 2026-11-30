"""Selections over scored n-best hypotheses: plain beam top-1, bar-sum reranked (two variants), oracle best-of-n.
Usage: select.py <scored_hyps.jsonl> [greedy_scored.jsonl]
Bar validity of a hypothesis: share of its bars whose every staff length equals the expected bar length E. E is the bar length of
the time signature in force in that hypothesis; where none is in force, E is the most common staff length over all bars (except the
first) of all hypotheses of that line. The first bar may be shorter than E (a pickup) if its staves agree.
strict:  highest validity, ties by log-prob.
samebars: as strict, but only among hypotheses with the same bar count as the top-1 (so dropping bars cannot raise validity)."""
import json, sys
from collections import Counter, defaultdict

rows = [json.loads(l) for l in open(sys.argv[1])]
bad = [r for r in rows if "error" in r]
rows = [r for r in rows if "error" not in r]
by = defaultdict(list)
for r in rows:
    by[r["page_id"]].append(r)
for v in by.values():
    v.sort(key=lambda r: -(r["logp"] if r["logp"] is not None else 0))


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


def pooled(sel):
    ed = sum(h["ed"] for h in sel.values()); ns = sum(h["ng"] + h["np"] for h in sel.values())
    return ed / ns, ed, ns


res = {}
top1, strict, same, oracle = {}, {}, {}, {}
valid_top1 = []
for pid, hs in by.items():
    E = expected(hs)
    for h in hs:
        h["valid"] = validity(h, E)
    t = hs[0]
    top1[pid] = t
    strict[pid] = max(hs, key=lambda h: (h["valid"], h["logp"]))
    sb = [h for h in hs if len(h["bars"]) == len(t["bars"])]
    same[pid] = max(sb, key=lambda h: (h["valid"], h["logp"]))
    oracle[pid] = min(hs, key=lambda h: (h["ed"] / max(1, h["ng"] + h["np"]), h["ed"]))
    valid_top1.append(t["valid"])
print(f"lines {len(by)}, hypotheses {len(rows)}, errors {len(bad)}, hyps per line {Counter(len(v) for v in by.values()).most_common(3)}")
for name, sel in (("beam top-1", top1), ("bar-sum strict", strict), ("bar-sum same bar count", same), ("oracle best-of-n", oracle)):
    n, ed, ns = pooled(sel)
    changed = sum(1 for p in sel if sel[p] is not top1[p])
    print(f"{name:26s} NED {n:.4f}  edits {ed}  symbols {ns}  lines changed vs top-1 {changed}")
print(f"top-1 hypotheses with every bar valid: {sum(1 for v in valid_top1 if v == 1.0)} of {len(valid_top1)}; mean validity {sum(valid_top1)/len(valid_top1):.3f}")
# among changed lines: did the choice help?
for name, sel in (("strict", strict), ("same bar count", same)):
    ch = [p for p in sel if sel[p] is not top1[p]]
    better = sum(1 for p in ch if sel[p]["ed"] < top1[p]["ed"]); worse = sum(1 for p in ch if sel[p]["ed"] > top1[p]["ed"])
    print(f"  {name}: changed {len(ch)}, fewer edits {better}, more edits {worse}, edit change {sum(sel[p]['ed'] - top1[p]['ed'] for p in ch)}")
if len(sys.argv) > 2:
    g = {json.loads(l)["page_id"]: json.loads(l) for l in open(sys.argv[2])}
    g = {p: r for p, r in g.items() if "error" not in r}
    n, ed, ns = pooled(g)
    print(f"{'greedy (this setup)':26s} NED {n:.4f}  edits {ed}  symbols {ns}  lines {len(g)}")
    # bar-sum on greedy + beam pool: does a validity-based switch away from greedy help?
