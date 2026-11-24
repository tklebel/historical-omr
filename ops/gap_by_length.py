"""Where does homr beat our models on tuning-dev? Per-page ed / gt_numsyms (not the headline omr_ned), split in thirds by gt_numsyms.
Reads data/eval/results/*/olimpic-scanned.tuning*.json; writes nothing; prints a table. Own runs: mean over their random starts."""
import json, numpy as np
R = "data/eval/results/"
T = "olimpic-scanned.tuning"
def pages(p): return {x["page_id"]: x for x in json.load(open(R + p))["pages"]}
def starts(name): return [pages(f"{name}/{T}{s}.json") for s in ("", ".s1", ".s2")]
homr = pages(f"homr-0.7.1/{T}.json")
ids = np.array(list(homr))
gt = np.array([homr[i]["gt_numsyms"] for i in ids])
cut = np.quantile(gt, [1 / 3, 2 / 3])
masks = [gt <= cut[0], (gt > cut[0]) & (gt <= cut[1]), gt > cut[1]]
ned = lambda x: x["ed"] / max(1, x["gt_numsyms"])
def row(P): return [round(float(np.mean([np.mean([ned(p[i]) for i in ids[m]]) for p in P])), 4) for m in masks]
print(f"thirds by gt_numsyms: cut at {cut[0]:.0f} and {cut[1]:.0f}; pages per third {[int(m.sum()) for m in masks]}")
print("model, short, middle, long (mean of ed/gt_numsyms; starts averaged)")
print("homr-0.7.1 (1 run)", row([homr]))
for n in ("vlm.a3.lmx.bs4", "smt.matched.lmx.256k", "f3.256k.both"): print(n, "(3 starts)", row(starts(n)))
