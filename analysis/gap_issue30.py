# #30 rule: paired page bootstrap (1,000 resamples, seed 0) of old-code (b34fce0) minus today's-code 3-seed mean NED.
import json, random, sys
sys.path.insert(0, "."); from eval.harness import _ned
R = "data/eval/results/"
A = [R+"stage1-data-recipe.olimpic-syn.n8000/olimpic-scanned.tuning"+s+".json" for s in ("", ".s1", ".s2")]  # old code b34fce0
B = [R+"stage1n-asconv.olimpic-syn.n8000/olimpic-scanned.tuning"+s+".json" for s in ("", ".s1", ".s2")]  # today's code
def load(paths):
    rs = [json.load(open(p)) for p in paths]
    return rs, [{p["page_id"]: p for p in r["pages"]} for r in rs]
ra, pa = load(A); rb, pb = load(B)
for r in ra + rb: print(r["model"], r.get("seed"), round(r["omr_ned"], 4), r["harness_hash"][:8], r["gt_hash"][:8])
assert len({r["harness_hash"] for r in ra+rb}) == 1 and len({r["gt_hash"] for r in ra+rb}) == 1
ids = sorted(pa[0]); assert all(set(d) == set(ids) for d in pa + pb)
m = lambda ps, s: sum(_ned([d[i] for i in s]) for d in ps) / len(ps)
rnd, diffs = random.Random(0), []
for _ in range(1000):
    s = [ids[rnd.randrange(len(ids))] for _ in ids]
    diffs.append(m(pa, s) - m(pb, s))
diffs.sort()
print("old-code mean", round(m(pa, ids), 4), "today-code mean", round(m(pb, ids), 4), "gap", round(m(pa, ids) - m(pb, ids), 4), "ci95", [round(diffs[25], 4), round(diffs[975], 4)], "n_pages", len(ids))
