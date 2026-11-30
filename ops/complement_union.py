"""Measure-level union on OLiMPiC scanned tuning: start from musvit's LMX; every inner bar that breaks the bar-sum rule is replaced by the same-numbered bar of the first of
roundC, homr (same number of bars as musvit) whose bar passes. Spliced lines are converted (train/lmx_target) and scored with the frozen comparison (musicdiff + harness._parse_csv, no ledger);
all other lines keep their stored score. usage: python ops/complement_union.py <musvit.jsonl> <roundC.jsonl> <homr.jsonl> <workdir>"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0, "ops"); sys.path.insert(0, ".")
import complement_oracle as C, lmx_rewards_145 as L
from eval import harness
from train.lmx_target import lmx_to_musicxml
work = Path(sys.argv[4]); work.mkdir(parents=True, exist_ok=True)
lm = [{r["page_id"]: r["lmx"] for r in map(json.loads, open(p)) if "lmx" in r} for p in sys.argv[1:4]]
def bars(text):
    """split into bars; each bar after the first gets the (staff, voice) state it starts in written out, because LMX only writes them on change"""
    toks = text.split(); out, cur, staff, voice = [], None, 1, 1
    for t in toks:
        if t == "measure":
            cur = [staff, voice, []]; out.append(cur)
        if t.startswith("staff:"): staff = int(t[6:])
        if t.startswith("voice:"): voice = int(t[6:])
        if cur is not None: cur[2].append(t)
    return out
def broken(text):
    ms = L.parse(L.strip_directions(text.split())); return {k for _, k in L.bar_sum(ms)}, len(ms)
new, nrep, changed = {}, 0, []
for i in C.ids:
    base = lm[0][i]; bb = bars(base); bad, nm = broken(base)
    if not bad: continue
    alts = []
    for d in lm[1:]:
        if i in d:
            b, n = broken(d[i])
            if n == nm: alts.append((bars(d[i]), b))
    out, rep = [], 0
    for k, (s, v, tk) in enumerate(bb):
        if k in bad:
            for ab, abad in alts:
                if k not in abad:
                    s, v, tk = ab[k]; rep += 1; break
        out.append((s, v, tk))
    if rep == 0: continue
    toks = []
    for k, (s, v, tk) in enumerate(out):
        toks += tk if k == 0 else [tk[0], f"staff:{s}", f"voice:{v}"] + tk[1:]
    new[i] = " ".join(toks); nrep += rep; changed.append(i)
print("lines with a spliced bar:", len(changed), "bars replaced:", nrep)
xml = work / "xml"; xml.mkdir(exist_ok=True)
fail = [i for i in changed if lmx_to_musicxml(new[i], xml / f"{i}.musicxml") != "ok"]
print("conversion failures:", len(fail), fail[:5])
man = {r["page_id"]: r for r in map(json.loads, open(C.R + "data/eval/olimpic-scanned/manifest.jsonl"))}
ok = [i for i in changed if i not in fail]
with tempfile.TemporaryDirectory(dir=work) as w:
    w = Path(w)
    for s in ("gt", "pred", "out"): (w / s).mkdir()
    for n, i in enumerate(ok):
        shutil.copy(man[i]["gt"], w / "gt" / f"{n}.musicxml"); shutil.copy(xml / f"{i}.musicxml", w / "pred" / f"{n}.musicxml")
    p = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt", "--predicted_folder", "pred", "--output_folder", "out"], cwd=w, capture_output=True, text=True)
    assert p.returncode == 0, p.stderr[-500:]
    pages = harness._parse_csv(w / "out" / "output.csv")
ed, ns = C.M["musvit"][0].copy(), C.M["musvit"][1].copy(); idx = {i: n for n, i in enumerate(C.ids)}
better = worse = same = 0
for n, i in enumerate(ok):
    j = idx[i]; e, s = pages[n]["ed"], pages[n]["numsyms"]
    better += e / s < ed[j] / ns[j]; worse += e / s > ed[j] / ns[j]; same += e / s == ed[j] / ns[j]
    ed[j], ns[j] = e, s
print("spliced lines better/worse/same than musvit's own line:", better, worse, same)
print("| selector | " + " | ".join(C.SPLITS) + " |")
print("| bar union | " + " | ".join("%.4f" % C.pooled(ed, ns, m) for m in C.SPLITS.values()) + " |")
json.dump({"changed": changed, "failed": fail}, open(work / "union_summary.json", "w"))
