"""T178 extra (cold-audit fixes): planted 5% miss share with a cluster bootstrap over the 300 source systems (3 seeds
= 3 copies each), by noise type (mixed, deletion-only, substitution-only), and for sources with 20-24 grams.
Rules: base0.25, min9, min10, min11. Needs tmp/t178/prep.pkl. Prints a table; changes nothing."""
import json, pickle, random, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT))
import t178_measure as M
from firewall.keys import SYM_N
prep = pickle.load(open(ROOT / "tmp/t178/prep.pkl", "rb"))
raw = json.loads((ROOT / "data/firewall/eval_grams.json").read_text())
ent = {k: {tuple(g) for g in v["grams"]} for k, v in raw.items()}
print("entries with 20-24 grams in the file:", sum(20 <= len(v) <= 24 for v in ent.values()), "of", len(ent),
      "; OLiMPiC:", sum(20 <= len(v) <= 24 for k, v in ent.items() if k.startswith("olimpic")))
def noisy(lns, rnd, rate, kinds):
    out = []
    for ln in lns:
        new = []
        for p in ln:
            if rnd.random() < rate:
                c = rnd.choice(kinds)
                if c == "sub": new.append(p + rnd.choice([-2, -1, 1, 2]))
                elif c == "ins": new += [p, p + rnd.choice([-5, -3, -2, 2, 3, 5])]
            else: new.append(p)
        out.append(new)
    g = set()
    for ln in out:
        iv = [b - a for a, b in zip(ln, ln[1:])]
        g |= {tuple(iv[i:i + SYM_N]) for i in range(len(iv) - SYM_N + 1)}
    return g
RULES = ["base0.25", "min9", "min10", "min11"]
VARS = {"mixed": ("sub", "del", "ins"), "deletion-only": ("del",), "substitution-only": ("sub",)}
res = {}  # (var, rule) -> {source: [missed of 3]}
for var, kinds in VARS.items():
    for key, lns in prep["planted_lines"].items():
        own = ent[f"olimpic-scanned-calib/{key}"]
        for seed in range(3):
            g = noisy(lns, random.Random(f"{key}|{seed}|0.05" + ("" if var == "mixed" else "|" + var)), 0.05, kinds)
            sh = len(g & own)
            for r in RULES:
                res.setdefault((var, r), {}).setdefault(key, []).append(not M.fires(r, sh, len(g), len(own)))
size = {k: len(ent[f"olimpic-scanned-calib/{k}"]) for k in prep["planted_lines"]}
def boot(d, keys, reps=4000):
    keys = list(keys); rnd = random.Random(1); v = []
    for _ in range(reps):
        s = [rnd.choice(keys) for _ in keys]
        v.append(sum(sum(d[k]) for k in s) / (3 * len(s)))
    v.sort(); return v[int(0.95 * reps)]
print("sources:", len(size), "; with 20-24 grams:", sum(20 <= x <= 24 for x in size.values()))
print("variant | rule | miss all 300 (n copies) | cluster up95 | 20-24 grams: miss (n sources) up95 | >=25 grams: miss")
for var in VARS:
    for r in RULES:
        d = res[(var, r)]
        allk = list(d); sm = [k for k in allk if size[k] <= 24]; lg = [k for k in allk if size[k] > 24]
        f = lambda ks: sum(sum(d[k]) for k in ks) / (3 * len(ks))
        print(var, "|", r, "|", f"{f(allk):.3f}", f"({3*len(allk)})", "|", f"{boot(d, allk):.3f}", "|", f"{f(sm):.3f} ({len(sm)})", f"{boot(d, sm):.3f}", "|", f"{f(lg):.3f}")
