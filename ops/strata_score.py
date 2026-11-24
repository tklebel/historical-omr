"""T203 STRATA. Per-stratum pooled OMR-NED for every system with an OLiMPiC scanned TUNING result file (data/eval/results/<model>/olimpic-scanned.tuning[.sN].json;
confirm/test files are never opened). NED = sum(ed)/sum(numsyms) over lines (harness definition), starts averaged; 95% interval = 2,000 resamples of SONGS
(with replacement, among songs present in the stratum), seed 1, same draws for all systems in a stratum so paired differences are valid.
Writes data/strata/strata_scores.tsv and data/strata/strata_diffs.tsv."""
import json, csv, re, os, glob
import numpy as np
R = "/data/nfs/ruggsea/historical-omr/"; S = R + "data/strata/"
man = [r for r in map(json.loads, open(R + "data/eval/olimpic-scanned/manifest.jsonl")) if r["tier"] == "tuning"]
ids = [r["page_id"] for r in man]; song = np.array([r["song"] for r in man]); assert len(ids) == 1396
dmg = {r["page_id"]: r for r in csv.DictReader(open(S + "line_damage.tsv"), delimiter="\t")}
yr = {r["song"]: r["year"] for r in csv.DictReader(open(S + "edition_years.tsv"), delimiter="\t")}
def band(y):
    if not y: return "year unknown"
    y = int(y); return "before 1850" if y < 1850 else "1850-1899" if y < 1900 else "1900-1929" if y < 1930 else "1930 and later"
strata = {"all lines": np.ones(len(ids), bool)}
for b in ["before 1850", "1850-1899", "1900-1929", "1930 and later", "year unknown"]:
    strata["year: " + b] = np.array([band(yr[s]) == b for s in song])
for col, labs in [("speckle", ["speckle low", "speckle mid", "speckle high"]), ("skew", ["skew <=0.1deg", "skew 0.2-0.4deg", "skew >=0.5deg"]),
                  ("staff_gap", ["gap small", "gap mid", "gap large"]), ("gray", ["two-level image", "gray scan, low mid-gray", "gray scan, high mid-gray"])]:
    v = np.array([dmg[i][col] for i in ids])
    for l in labs: strata[f"{col}: {l}"] = v == l
RES = R + "data/eval/results/"
systems = {}
for d in sorted(os.listdir(RES)):
    fs = sorted(f for f in glob.glob(RES + d + "/olimpic-scanned.tuning*.json") if re.search(r"olimpic-scanned\.tuning(\.s\d+)?\.json$", f))
    if fs: systems[d] = fs
E, N = {}, {}
for d, fs in systems.items():
    e, n = [], []
    for f in fs:
        P = {p["page_id"]: p for p in json.load(open(f))["pages"]}
        if not all(i in P for i in ids): print("SKIP (missing pages)", f); break
        e.append([P[i]["ed"] for i in ids]); n.append([P[i]["numsyms"] for i in ids])
    else: E[d] = np.array(e, float); N[d] = np.array(n, float)
print(len(E), "systems scored")
songs = sorted(set(song)); sidx = {s: k for k, s in enumerate(songs)}; sl = np.array([sidx[s] for s in song])
def per_song(M, mask):   # (starts, lines) -> (starts, songs) sums over masked lines
    out = np.zeros((M.shape[0], len(songs)))
    for k in range(M.shape[0]): np.add.at(out[k], sl[mask], M[k][mask])
    return out
rows, diffs = [], []
KEY = [("vlm.a3.lmx.bs4", "homr-0.7.1"), ("vlm.a3.lmx.bs4", "copista-28m-1.3.4"), ("smt.matched.lmx.256k", "homr-0.7.1"), ("vlm.a3.lmx.bs4", "smt.matched.lmx.256k"), ("copista-28m-1.3.4", "homr-0.7.1")]
for sname, mask in strata.items():
    ns = len(set(song[mask]))
    if ns == 0: print('EMPTY stratum', sname); continue
    rng = np.random.default_rng(1)
    present = np.array(sorted({sidx[s] for s in song[mask]})); draws = rng.integers(0, len(present), (2000, len(present)))
    cnt = np.stack([np.bincount(present[dr], minlength=len(songs)) for dr in draws])      # (2000, songs)
    est = {}
    for d in E:
        pe, pn = per_song(E[d], mask), per_song(N[d], mask)
        point = float(np.mean(pe.sum(1) / pn.sum(1)))
        be = cnt @ pe.T; bn = cnt @ pn.T                       # (2000, starts)
        boot = np.mean(be / bn, axis=1); est[d] = (point, boot)
        lo, hi = np.percentile(boot, [2.5, 97.5])
        rows.append([d, len(E[d]), sname, int(mask.sum()), ns, "THIN" if ns < 10 else "", f"{point:.4f}", f"{lo:.4f}", f"{hi:.4f}"])
    for a, b in KEY:
        if a in est and b in est:
            dp = est[a][0] - est[b][0]; db = est[a][1] - est[b][1]; lo, hi = np.percentile(db, [2.5, 97.5])
            diffs.append([a, b, sname, int(mask.sum()), ns, "THIN" if ns < 10 else "", f"{dp:+.4f}", f"{lo:+.4f}", f"{hi:+.4f}", "no" if lo <= 0 <= hi else "yes"])
w = lambda p, h, r: (lambda f: (f.write("\t".join(h) + "\n"), [f.write("\t".join(map(str, x)) + "\n") for x in r]))(open(p, "w"))
w(S + "strata_scores.tsv", ["system", "n_starts", "stratum", "n_lines", "n_songs", "thin", "ned", "ci95_lo", "ci95_hi"], rows)
w(S + "strata_diffs.tsv", ["a", "b", "stratum", "n_lines", "n_songs", "thin", "a_minus_b", "ci95_lo", "ci95_hi", "interval_excludes_0"], diffs)
