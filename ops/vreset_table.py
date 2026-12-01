"""Table for docs/reviews/voice_reset_1201.md: voice-block reset before/after per start and set, from the per-page result files.
For each (variant, set): OMR-NED before, after, difference per start; mean of 3; lines changed / better / worse (by edit count);
song-level paired bootstrap of the pooled-over-starts difference (2,000 resamples, seed 0, whole songs).  usage: python ops/vreset_table.py"""
import json, os, random
from collections import defaultdict
R = "data/eval/results/"
SETS = ["olimpic-scanned", "smb-dev2", "olimpic-drawn"]
VARIANTS = {"greedy": ("hero1.mix50.s{n}.step96000", "hero1.mix50.s{n}.step96000.vreset"),
            "beam8 rerank": ("hero1.mix50.s{n}.step96000.beam8rerank.shared", "hero1.mix50.s{n}.step96000.beam8rerank.vreset"),
            "averaged + rerank": ("hero1.mix50.s{n}.avgB.beam8rerank", "hero1.mix50.s{n}.avgB.beam8rerank.vreset")}
def pages(m, s):
    f = f"{R}{m}/{s}.tuning.json"
    if not os.path.exists(f): f = f"{R}{m}/{s}.tuning.{m.split('.')[2]}.json"   # greedy starts 1 and 2 are seed-labelled files
    return {p["page_id"]: p for p in json.load(open(f))["pages"]}
ned = lambda ps: sum(p["ed"] for p in ps) / sum(p["numsyms"] for p in ps)
for v, (b, a) in VARIANTS.items():
    for s in SETS:
        B = [pages(b.format(n=n), s) for n in range(3)]; A = [pages(a.format(n=n), s) for n in range(3)]
        row = []; chg = bet = wor = 0; tot = 0
        for n in range(3):
            nb, na = ned(B[n].values()), ned(A[n].values()); row.append((nb, na))
            for k in B[n]:
                tot += 1; d = A[n][k]["ed"] - B[n][k]["ed"]; chg += d != 0; bet += d < 0; wor += d > 0
        songs = defaultdict(list)
        for k, p in B[0].items(): songs[p["song"]].append(k)
        keys = sorted(songs); rng = random.Random(0); diffs = []
        def pooled(ids):
            return (ned([B[n][i] for n in range(3) for i in ids]), ned([A[n][i] for n in range(3) for i in ids]))
        for _ in range(2000):
            ids = [i for s_ in (rng.choice(keys) for _ in keys) for i in songs[s_]]
            x, y = pooled(ids); diffs.append(y - x)
        diffs.sort()
        mb = sum(r[0] for r in row) / 3; ma = sum(r[1] for r in row) / 3
        print(f"| {v} | {s} | " + " | ".join(f"{x:.4f} > {y:.4f} ({y-x:+.4f})" for x, y in row) +
              f" | {mb:.4f} > {ma:.4f} ({ma-mb:+.4f}) | [{diffs[49]:+.4f}, {diffs[1949]:+.4f}] | {chg}/{tot} changed, {bet} better, {wor} worse |")
