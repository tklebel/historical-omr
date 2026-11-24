"""T203 STRATA side check: share of tuplet lines (time-modification in the answer, tuning tier) per stratum, and 7B-minus-homr NED on non-tuplet lines only."""
import json, csv, numpy as np
R = "/data/nfs/ruggsea/historical-omr/"; S = R + "data/strata/"
man = [r for r in map(json.loads, open(R + "data/eval/olimpic-scanned/manifest.jsonl")) if r["tier"] == "tuning"]
tup = np.array(["<time-modification" in open(r["gt"], encoding="utf-8").read() for r in man]); song = np.array([r["song"] for r in man]); ids = [r["page_id"] for r in man]
yr = {r["song"]: r["year"] for r in csv.DictReader(open(S + "edition_years.tsv"), delimiter="\t")}
band = lambda y: "year unknown" if not y else "before 1850" if int(y) < 1850 else "1850-1899" if int(y) < 1900 else "1900-1929"
dmg = {r["page_id"]: r for r in csv.DictReader(open(S + "line_damage.tsv"), delimiter="\t")}
def load(d, fs): 
    P = [{p["page_id"]: p for p in json.load(open(R + "data/eval/results/" + f))["pages"]} for f in fs]
    return np.array([[p[i]["ed"] for i in ids] for p in P], float), np.array([[p[i]["numsyms"] for i in ids] for p in P], float)
M = {"7B": load("v", ["vlm.a3.lmx.bs4/olimpic-scanned.tuning%s.json" % s for s in ("", ".s1", ".s2")]), "homr": load("h", ["homr-0.7.1/olimpic-scanned.tuning.json"])}
ned = lambda m, mk: float(np.mean([e[mk].sum() / n[mk].sum() for e, n in zip(*M[m])]))
print("stratum | lines | tuplet share | 7B all | homr all | 7B non-tuplet | homr non-tuplet")
groups = {"all": np.ones(len(ids), bool)}
groups.update({"year: " + b: np.array([band(yr[s]) == b for s in song]) for b in ["before 1850", "1850-1899", "1900-1929", "year unknown"]})
for col in ["speckle", "skew", "staff_gap", "gray"]:
    v = np.array([dmg[i][col] for i in ids]); groups.update({f"{col}: {u}": v == u for u in dict.fromkeys(v)})
for g, mk in groups.items():
    nt = mk & ~tup
    print(f"{g} | {int(mk.sum())} | {tup[mk].mean():.2f} | {ned('7B', mk):.4f} | {ned('homr', mk):.4f} | {ned('7B', nt):.4f} | {ned('homr', nt):.4f}")
