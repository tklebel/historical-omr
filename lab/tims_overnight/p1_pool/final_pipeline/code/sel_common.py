"""Frozen #53 selection rule (functions copied verbatim from ceilings/beam/select.py, the s0 run) plus loaders.
samebars (primary): among hypotheses with the beam top-1's bar count, highest bar validity, ties by log-prob.
strict (secondary): highest bar validity over all hypotheses, ties by log-prob."""
import json
from collections import Counter, defaultdict


def load_scored(path):
    rows = [json.loads(l) for l in open(path)]
    bad = [r for r in rows if "error" in r]
    rows = [r for r in rows if "error" not in r]
    by = defaultdict(list)
    for r in rows:
        by[r["page_id"]].append(r)
    for v in by.values():
        v.sort(key=lambda r: -(r["logp"] if r["logp"] is not None else 0))
    return by, bad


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


def selections(by):
    """{name: {page_id: hypothesis row}} for top1, samebars, strict, oracle."""
    top1, strict, same, oracle = {}, {}, {}, {}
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
    return {"top1": top1, "samebars": same, "strict": strict, "oracle": oracle}


def pooled(sel, pids=None):
    pids = list(sel) if pids is None else pids
    ed = sum(sel[p]["ed"] for p in pids); ns = sum(sel[p]["ng"] + sel[p]["np"] for p in pids)
    return ed / ns if ns else 0.0
