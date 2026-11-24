"""T203 STRATA. line_damage_raw.tsv -> line_damage.tsv with stratum labels. Cut points come from the damage measures only (never from scores)."""
import csv, numpy as np, json
R = "/data/nfs/ruggsea/historical-omr/data/strata/"
r = list(csv.DictReader(open(R + "line_damage_raw.tsv"), delimiter="\t"))
f = lambda k: np.array([float(a[k]) for a in r])
speck, skew, gap, lev, mid = f("speck_per_mp"), np.abs(f("skew_deg")), f("staff_gap"), f("graylevels"), f("mid_frac")
q = lambda x: np.quantile(x, [1/3, 2/3])
sq, gq = q(speck), q(gap)
gmid = np.median(mid[lev > 16])
cuts = dict(speck_t1=float(sq[0]), speck_t2=float(sq[1]), gap_t1=float(gq[0]), gap_t2=float(gq[1]), skew_lo=0.1, skew_hi=0.5, gray_levels_split=16, gray_mid_median=float(gmid))
def tri(x, a, b, names): return np.where(x <= a, names[0], np.where(x <= b, names[1], names[2]))
lab = dict(
 speckle=tri(speck, sq[0], sq[1], ["speckle low", "speckle mid", "speckle high"]),
 skew=tri(skew, 0.1, 0.45, ["skew <=0.1deg", "skew 0.2-0.4deg", "skew >=0.5deg"]),
 staff_gap=tri(gap, gq[0], gq[1], ["gap small", "gap mid", "gap large"]),
 gray=np.where(lev <= 16, "two-level image", np.where(mid <= gmid, "gray scan, low mid-gray", "gray scan, high mid-gray")))
cols = ["page_id", "song", "W", "H", "speck_per_mp", "abs_skew_deg", "staff_gap", "line_thick", "graylevels", "mid_frac"]
with open(R + "line_damage.tsv", "w") as o:
    o.write("\t".join(cols + list(lab)) + "\n")
    for i, a in enumerate(r):
        o.write("\t".join([a["page_id"], a["song"], a["W"], a["H"], a["speck_per_mp"], str(skew[i]), a["staff_gap"], a["line_thick"], a["graylevels"], a["mid_frac"]] + [str(lab[k][i]) for k in lab]) + "\n")
json.dump(cuts, open(R + "damage_cuts.json", "w"), indent=1)
print(json.dumps(cuts, indent=1))
for k, v in lab.items(): print(k, {u: int(c) for u, c in zip(*np.unique(v, return_counts=True))})
