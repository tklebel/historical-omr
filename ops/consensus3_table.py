"""Table for docs/reviews/consensus3_1201.md: consensus of three starts vs the per-start full stack (avgB + beam 8 rerank + voice reset).
Per set: NED of each start, mean, consensus, difference to the mean; song-level paired bootstrap (whole songs, 2,000 resamples, seed 0) of
consensus minus the mean of the three starts' pooled NED.  usage: python ops/consensus3_table.py"""
import json, random
from collections import defaultdict
R = "data/eval/results/"
ned = lambda ps: sum(p["ed"] for p in ps) / sum(p["numsyms"] for p in ps)
def pages(m, s): return {p["page_id"]: p for p in json.load(open(f"{R}{m}/{s}.tuning.json"))["pages"]}
for s in ["olimpic-scanned", "smb-dev2", "olimpic-drawn"]:
    S = [pages(f"hero1.mix50.s{n}.avgB.beam8rerank.vreset", s) for n in range(3)]
    C = pages("hero1.mix50.consensus3.avgB.beam8rerank.vreset", s)
    songs = defaultdict(list)
    for k, p in S[0].items(): songs[p["song"]].append(k)
    keys = sorted(songs); rng = random.Random(0); diffs = []
    for _ in range(2000):
        ids = [i for s_ in (rng.choice(keys) for _ in keys) for i in songs[s_]]
        diffs.append(ned([C[i] for i in ids]) - sum(ned([S[n][i] for i in ids]) for n in range(3)) / 3)
    diffs.sort()
    per = [ned(x.values()) for x in S]; m = sum(per) / 3; c = ned(C.values())
    worse = sum(C[k]["ed"] > sum(S[n][k]["ed"] for n in range(3)) / 3 for k in C); better = sum(C[k]["ed"] < sum(S[n][k]["ed"] for n in range(3)) / 3 for k in C)
    print(f"| {s} | " + " | ".join(f"{x:.4f}" for x in per) + f" | {m:.4f} | {c:.4f} | {c-m:+.4f} | [{diffs[49]:+.4f}, {diffs[1949]:+.4f}] | {len(C)} lines, {better} better / {worse} worse than start mean |")
