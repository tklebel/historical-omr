"""Song-level paired bootstrap of the NED change: greedy -> beam top-1 -> bar-sum (same bar count). Usage: boot.py <beam8_scored> <greedy_scored>"""
import json, sys, random
from collections import defaultdict
sys.argv += []
exec(open("/data/nfs/tims/historical-omr-errors/ceil_beam/scripts/select.py").read().split("res = {}")[0].replace("rows = [json.loads(l) for l in open(sys.argv[1])]", "rows = [json.loads(l) for l in open(sys.argv[1])]"))
MAN = {json.loads(l)["page_id"]: json.loads(l) for l in open("/data/nfs/datasets/historical-omr/eval/olimpic-scanned/manifest.jsonl")}
g = {json.loads(l)["page_id"]: json.loads(l) for l in open(sys.argv[2])}
sel_top, sel_bs = {}, {}
for pid, hs in by.items():
    E = expected(hs)
    for h in hs: h["valid"] = validity(h, E)
    t = hs[0]; sel_top[pid] = t
    sb = [h for h in hs if len(h["bars"]) == len(t["bars"])]
    sel_bs[pid] = max(sb, key=lambda h: (h["valid"], h["logp"]))
songs = defaultdict(list)
for p in by: songs[MAN[p]["song"]].append(p)
S = list(songs)
def ned(sel, ps): return sum(sel[p]["ed"] for p in ps) / sum(sel[p]["ng"] + sel[p]["np"] for p in ps)
random.seed(0)
for name, a, b in (("greedy -> bar-sum", g, sel_bs), ("greedy -> beam top-1", g, sel_top), ("beam top-1 -> bar-sum", sel_top, sel_bs)):
    d = []
    for _ in range(2000):
        ps = [p for s in random.choices(S, k=len(S)) for p in songs[s]]
        d.append(ned(b, ps) - ned(a, ps))
    d.sort(); print(f"{name:24s} delta {ned(b, list(by)) - ned(a, list(by)):+.4f}  95% CI [{d[50]:+.4f}, {d[1949]:+.4f}]  (songs {len(S)})")
