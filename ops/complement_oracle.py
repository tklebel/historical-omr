"""Do homr's errors complement ours? Oracle best-of-N per line on OLiMPiC scanned tuning (read-only on stored harness results)."""
import json, itertools, numpy as np
from PIL import Image
R = "/data/nfs/ruggsea/historical-omr/"; RES = R + "data/eval/results/"
man = [r for r in map(json.loads, open(R + "data/eval/olimpic-scanned/manifest.jsonl")) if r["tier"] == "tuning"]
ids = [r["page_id"] for r in man]
tup = np.array(["<time-modification" in open(r["gt"], encoding="utf-8").read() for r in man])
wide = np.array([Image.open(r["image"]).size[0] > 1024 for r in man])
import os
FILES = {"musvit": os.environ.get("MUSVIT_RESULT", "musvit40k.ft/olimpic-scanned.tuning.s1.json"), "roundC": "beat2.agerender/olimpic-scanned.tuning.json",
         "homr": "homr-0.7.1/olimpic-scanned.tuning.json"}
def load(f):
    d = json.load(open(RES + f)); p = {x["page_id"]: x for x in d["pages"]}
    return np.array([p[i]["ed"] for i in ids], float), np.array([p[i]["numsyms"] for i in ids], float), d["omr_ned"]
M = {k: load(f) for k, f in FILES.items()}
SPLITS = {"all": np.ones(len(ids), bool), "tuplet": tup, "no tuplet": ~tup, "width<=1024": ~wide, "width>1024": wide}
def pooled(ed, ns, mk): return ed[mk].sum() / ns[mk].sum()
def pick(names, how="ratio"):
    ed = np.stack([M[n][0] for n in names]); ns = np.stack([M[n][1] for n in names])
    j = (ed / ns).argmin(0) if how == "ratio" else ed.argmin(0)   # argmin: first model wins ties
    r = np.arange(len(ids)); return ed[j, r], ns[j, r], j
if __name__ == "__main__":
    print("n lines", len(ids), "tuplet", tup.sum(), "wide", wide.sum())
    for k in M: print(k, "reported", round(M[k][2], 4), "pooled", round(pooled(M[k][0], M[k][1], SPLITS["all"]), 4))
    rows = {k: (M[k][0], M[k][1]) for k in M}
    combos = {"oracle(musvit,homr)": ["musvit", "homr"], "oracle(musvit,roundC)": ["musvit", "roundC"],
              "oracle(roundC,homr)": ["roundC", "homr"], "oracle(all three)": ["musvit", "roundC", "homr"]}
    for how in ("ratio", "ed"):
        out = dict(rows); 
        for n, c in combos.items(): out[n] = pick(c, how)[:2]
        print("\nselect by min per-line", how); print("| " + " | ".join(["row"] + list(SPLITS)) + " |")
        for n, (e, s) in out.items(): print("| " + " | ".join([n] + ["%.4f" % pooled(e, s, m) for m in SPLITS.values()]) + " |")
    ned = {k: M[k][0] / M[k][1] for k in M}
    j = np.stack([ned[k] for k in ["musvit", "roundC", "homr"]]).argmin(0)
    print("\noutright wins (min per-line NED, 3 models; ties to first):", {k: int((j == i).sum()) for i, k in enumerate(["musvit", "roundC", "homr"])})
    for a, b in [("musvit", "homr"), ("musvit", "roundC"), ("roundC", "homr")]:
        ties = int((ned[a] == ned[b]).sum()); print(a, "better than", b, int((ned[a] < ned[b]).sum()), "worse", int((ned[a] > ned[b]).sum()), "tie", ties,
              "| pearson", round(np.corrcoef(ned[a], ned[b])[0, 1], 3), "spearman", round(np.corrcoef(np.argsort(np.argsort(ned[a])), np.argsort(np.argsort(ned[b])))[0, 1], 3))
