"""Greedy / beam 8 / beam 8 + rerank for one run on one set, with the tuplet split and paired song-bootstrap intervals (same functions as ops/beam_rerank_table.py).
usage: python ops/hero_table.py <greedy result json> <beam8 result json> <rerank result json> <eval_set>"""
import io, sys, contextlib
sys.path.insert(0, "ops")
with contextlib.redirect_stdout(io.StringIO()):   # the table module prints on import
    pass
import importlib.util, numpy as np
src = open("ops/beam_rerank_table.py").read().split('print("| model')[0]
exec(src)
g, b, r, s = sys.argv[1:5]
res = {"greedy": load(g), "beam 8 top-1": load(b), "beam 8 + bar-sum rerank": load(r)}
ids, songs, *_ = res["greedy"]; tm = tuplet_mask(s, ids)
print("| variant | OMR-NED | n | tuplet lines (n) | no-tuplet lines (n) | gain vs greedy [95% CI] | gain vs top-1 [95% CI] |\n|---|---|---|---|---|---|---|")
for k, (i2, _, ed, n) in res.items():
    assert i2 == ids
    c = lambda m: f"{ed[m].sum()/n[m].sum():.4f} ({int(m.sum())})"
    f = lambda x: "" if x is None else f"{x[0]:+.4f} [{x[1]:+.4f}, {x[2]:+.4f}]"
    gg = boot(res["greedy"][2], res["greedy"][3], ed, n, songs) if k != "greedy" else None
    tt = boot(res["beam 8 top-1"][2], res["beam 8 top-1"][3], ed, n, songs) if k == "beam 8 + bar-sum rerank" else None
    print(f"| {k} | {ed.sum()/n.sum():.4f} | {len(ids)} | {c(tm)} | {c(~tm)} | {f(gg)} | {f(tt)} |")
