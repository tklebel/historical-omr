"""Tuplet-based selectors (and the bar-sum rule) on one set. usage:
python ops/complement_tuplet.py <manifest.jsonl> <musvit.json> <roundC.json> <homr.json> <musvit.jsonl> <roundC.jsonl> <homr.jsonl>   (.json = stored harness result with per-line ed/numsyms; .jsonl rows {"page_id","lmx"})"""
import json, re, sys
import numpy as np
sys.path.insert(0, "ops")
import lmx_rewards_145 as L
man = [r for r in map(json.loads, open(sys.argv[1])) if r["tier"] == "tuning"]; ids = [r["page_id"] for r in man]; n = len(ids)
tup_truth = np.array(["<time-modification" in open(r["gt"], encoding="utf-8").read() for r in man])
res = []
for f in sys.argv[2:5]:
    p = {x["page_id"]: x for x in json.load(open(f))["pages"]}; res.append((np.array([p[i]["ed"] for i in ids], float), np.array([p[i]["numsyms"] for i in ids], float)))
lm = [{r["page_id"]: r["lmx"] for r in map(json.loads, open(p)) if "lmx" in r} for p in sys.argv[5:8]]
INF = 10**6; R = re.compile(r"^\d+in\d+$")
ntup = np.array([[sum(bool(R.match(t)) for t in d[i].split()) if i in d else 0 for i in ids] for d in lm])
bar = np.array([[len(L.check(d[i])["bar_sum"]) if i in d else INF for i in ids] for d in lm])
def pool(j, mk):
    ed = np.stack([r[0] for r in res]); ns = np.stack([r[1] for r in res]); r_ = np.arange(n)
    return ed[j, r_][mk].sum() / ns[j, r_][mk].sum()
S = {"musvit": np.zeros(n, int), "round C alone": np.ones(n, int), "homr alone": np.full(n, 2)}
S["bar-sum, musvit|homr"] = np.where(bar[2] < bar[0], 2, 0)
S["bar-sum, all three"] = bar.argmin(0)
S["T1 more tuplet tokens wins, musvit|homr"] = np.where(ntup[2] > ntup[0], 2, 0)
S["T1 more tuplet tokens wins, all three (ties musvit)"] = ntup.argmax(0)
S["T2 homr if musvit has no tuplet, homr has, homr bar-sum <= musvit"] = np.where((ntup[0] == 0) & (ntup[2] > 0) & (bar[2] <= bar[0]), 2, 0)
S["T2 incl. round C: first of roundC, homr with tuplet, bar-sum <= musvit"] = np.where((ntup[0] == 0) & (ntup[1] > 0) & (bar[1] <= bar[0]), 1, np.where((ntup[0] == 0) & (ntup[2] > 0) & (bar[2] <= bar[0]), 2, 0))
S["T2 then bar-sum elsewhere"] = np.where((ntup[0] == 0) & (ntup[2] > 0) & (bar[2] <= bar[0]), 2, np.where(bar[2] < bar[0], 2, 0))
mk = {"all": np.ones(n, bool), "tuplet lines": tup_truth, "other lines": ~tup_truth}
print("lines", n, "tuplet", int(tup_truth.sum()), "| lines where musvit has no tuplet token but homr does:", int(((ntup[0] == 0) & (ntup[2] > 0)).sum()),
      "| of those true tuplet lines:", int(((ntup[0] == 0) & (ntup[2] > 0) & tup_truth).sum()))
print("| selector | all | tuplet lines | other lines | picks musvit/roundC/homr |\n|---|---|---|---|---|")
for k, j in S.items():
    print(f"| {k} | " + " | ".join("%.4f" % pool(j, m) for m in mk.values()) + f" | {int((j==0).sum())}/{int((j==1).sum())}/{int((j==2).sum())} |")
