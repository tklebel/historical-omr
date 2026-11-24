"""Edit counts per class from harness result files (the 'errors' dict on every page of data/eval/results/<model>/*.json).
Several files for one model (seeds) are averaged. usage: python ops/edit_classes.py name=file[,file...] name2=file ...  -> markdown table"""
import json
import sys
from collections import Counter

cols, totals = {}, {}
for arg in sys.argv[1:]:
    name, files = arg.split("=")
    files = files.split(",")
    c, ed, gt, nrep = Counter(), 0, 0, 0
    for f in files:
        d = json.load(open(f))
        for p in d["pages"]:
            c.update(p["errors"])
            ed += p["ed"]
            gt += p["gt_numsyms"]
        nrep += d["n_replaced_by_placeholder"]
    k = len(files)
    cols[name] = {a: b / k for a, b in c.items()}
    totals[name] = (ed / k, gt / k, k, nrep / k)
    assert abs(sum(c.values()) - ed) < 1e-6, f"{name}: class sum != edit distance total"
names = list(cols)
classes = sorted({a for n in names for a in cols[n]}, key=lambda a: -cols[names[0]].get(a, 0))
print("| class | " + " | ".join(f"{n} (n={totals[n][2]})" for n in names) + " |")
print("|---|" + "---|" * len(names))
for a in classes:
    print(f"| {a} | " + " | ".join(f"{cols[n].get(a, 0):,.0f} ({100 * cols[n].get(a, 0) / totals[n][0]:.1f}%)" for n in names) + " |")
print("| TOTAL edits | " + " | ".join(f"{totals[n][0]:,.0f}" for n in names) + " |")
print("| GT symbols | " + " | ".join(f"{totals[n][1]:,.0f}" for n in names) + " |")
print("| placeholders (mean) | " + " | ".join(f"{totals[n][3]:.1f}" for n in names) + " |")
