"""Compare system cutters (systems.json files of ops/page_reader.py find and ops/legato_cutter.py) on SMB dev2 pages (truth boxes) and by count.
  python ops/cutter_compare.py DIR   (DIR = docs/reviews/page_cutter_1201)"""
import json, sys
from collections import Counter
from pathlib import Path
D = Path(sys.argv[1])
MV, MX, MIN_U = 3.0, 2.0, 4.0
def iou(a, b):
    ix = max(0, min(a[2], b[2]) - max(a[0], b[0])); iy = max(0, min(a[3], b[3]) - max(a[1], b[1])); i = ix * iy
    u = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - i
    return i / u if u else 0
def match(found, truth, thr=0.5):
    pairs = sorted(((iou(f, t), i, j) for i, f in enumerate(found) for j, t in enumerate(truth)), reverse=True)
    uf, ut = set(), set()
    for v, i, j in pairs:
        if v <= thr: break
        if i not in uf and j not in ut: uf.add(i); ut.add(j)
    return len(uf)
def padded(s, W, H):
    u = max(s["unit"], MIN_U); x0, y0, x1, y1 = s["box"]
    return [max(0, x0-MX*u), max(0, y0-MV*u), min(W, x1+MX*u), min(H, y1+MV*u)]
reg = json.load(open(D/"smb_regions.json"))
out = {}
for name, f in [("homr", "homr_smb.systems.json"), ("legato2", "legato_smb.systems.json")]:
    sy = json.load(open(D/f)); r = {"pages": 0, "found": 0, "truth": 0, "matched": 0, "same_count": 0, "zero_found": 0, "over": 0, "under": 0, "failed": 0}
    for pid, reg_p in reg.items():
        s = sy.get(pid)
        if s is None: continue
        truth = [x["box"] for x in reg_p["regions"] if x["has_kern"]]
        if s["status"] == "finder_failed": r["failed"] += 1
        found = [padded(x, reg_p["W"], reg_p["H"]) if name == "homr" else x["box"] for x in s["systems"]]
        r["pages"] += 1; r["found"] += len(found); r["truth"] += len(truth); r["matched"] += match(found, truth)
        r["same_count"] += len(found) == len(truth); r["zero_found"] += len(found) == 0
        r["over"] += len(found) > len(truth); r["under"] += len(found) < len(truth)
    r["precision"] = round(r["matched"]/r["found"], 3) if r["found"] else None; r["recall"] = round(r["matched"]/r["truth"], 3)
    out[name] = r
print(json.dumps(out, indent=1))
# Lieder and pool: counts
for setname, hf, lf in [("lieder", "homr_lieder.systems.json", "legato_lieder.systems.json"), ("pool", "homr_pool.systems.json", "legato_pool.systems.json")]:
    h = json.load(open(D/hf)); l = json.load(open(D/lf))
    ids = [p for p in l if p in h]
    nh = {p: len(h[p]["systems"]) for p in ids}; nl = {p: len(l[p]["systems"]) for p in ids}
    print(setname, "pages", len(ids), "homr zero", sum(v == 0 for v in nh.values()), "legato zero", sum(v == 0 for v in nl.values()),
          "both zero", sum(nh[p] == 0 and nl[p] == 0 for p in ids), "same count", sum(nh[p] == nl[p] for p in ids),
          "homr total", sum(nh.values()), "legato total", sum(nl.values()),
          "legato failed", sum(l[p]["status"] == "finder_failed" for p in ids))
    json.dump({p: [nh[p], nl[p]] for p in ids}, open(D/f"counts_{setname}.json", "w"))
