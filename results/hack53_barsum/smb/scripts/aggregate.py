"""Issue #53 arm 2 (SMB dev2): build results.json and results.md from scored hypotheses only (no typed numbers).
Usage: aggregate.py <out_root> <start> [<start> ...]   (each start dir holds greedy_scored.jsonl and beam8_scored.jsonl)
Selections, identical to ceil_beam/scripts/select.py (frozen rule, not changed):
  top1      beam-8 hypothesis with the highest log-prob
  samebars  (primary) highest bar validity among hypotheses with the same bar count as top1, ties by log-prob
  strict    (secondary) highest bar validity among all hypotheses, ties by log-prob
  oracle    fewest edits per symbol among the 8 (uses the truth; ceiling only)
Bootstrap: resample SMB work groups ("song" field, 48 groups) with replacement, 2,000 times, seed 0; paired within start;
the mean-over-starts interval resamples the same songs for every start in each draw."""
import json, os, random, sys
from collections import Counter, defaultdict

ROOT = sys.argv[1]; STARTS = sys.argv[2:]
MAN = {json.loads(l)["page_id"]: json.loads(l) for l in open(os.environ["MAN"])}


def expected(hs):
    c = Counter()
    for h in hs:
        for i, b in enumerate(h["bars"]):
            if i and len(set(b)) == 1:
                c[b[0]] += 1
    return c.most_common(1)[0][0] if c else None


def validity(h, E):
    if not h["ok"] or not h["bars"]:
        return 0.0
    good = 0
    for i, (b, t) in enumerate(zip(h["bars"], h["ts"])):
        e = t if t is not None else E
        if e is None:
            continue
        if all(abs(x - e) < 1e-3 for x in b) or (i == 0 and len(set(b)) == 1 and b[0] < e):
            good += 1
    return good / len(h["bars"])


def load(path):
    rows = [json.loads(l) for l in open(path)]
    err = [r for r in rows if "error" in r]
    return [r for r in rows if "error" not in r], err


def selections(start):
    beam, berr = load(f"{ROOT}/{start}/beam8_scored.jsonl")
    greedy, gerr = load(f"{ROOT}/{start}/greedy_scored.jsonl")
    by = defaultdict(list)
    for r in beam:
        by[r["page_id"]].append(r)
    sel = {"greedy": {r["page_id"]: r for r in greedy}, "top1": {}, "samebars": {}, "strict": {}, "oracle": {}}
    for pid, hs in by.items():
        hs.sort(key=lambda r: -(r["logp"] if r["logp"] is not None else 0))
        E = expected(hs)
        for h in hs:
            h["valid"] = validity(h, E)
        t = hs[0]
        sel["top1"][pid] = t
        sb = [h for h in hs if len(h["bars"]) == len(t["bars"])]
        sel["samebars"][pid] = max(sb, key=lambda h: (h["valid"], h["logp"]))
        sel["strict"][pid] = max(hs, key=lambda h: (h["valid"], h["logp"]))
        sel["oracle"][pid] = min(hs, key=lambda h: (h["ed"] / max(1, h["ng"] + h["np"]), h["ed"]))
    checks = {"beam_rows_with_error": len(berr), "greedy_rows_with_error": len(gerr), "lines_beam": len(by), "lines_greedy": len(sel["greedy"]),
              "hyps_per_line": dict(Counter(len(v) for v in by.values())),
              "greedy_conversion_failures": sum(1 for r in greedy if not r["ok"]),
              "top1_conversion_failures": sum(1 for p in sel["top1"] if not sel["top1"][p]["ok"])}
    return sel, checks


def ned(sel, ps):
    return sum(sel[p]["ed"] for p in ps) / sum(sel[p]["ng"] + sel[p]["np"] for p in ps)


METHODS = ["greedy", "top1", "samebars", "strict", "oracle"]
res = {"starts": {}, "manifest": os.environ["MAN"]}
allsel = {}
for s in STARTS:
    sel, checks = selections(s)
    common = sorted(set.intersection(*[set(sel[m]) for m in METHODS]))
    allsel[s] = (sel, common)
    songs = defaultdict(list)
    for p in common:
        songs[MAN[p]["song"]].append(p)
    S = sorted(songs)
    random.seed(0)
    draws = []
    for _ in range(2000):
        ps = [p for g in random.choices(S, k=len(S)) for p in songs[g]]
        draws.append({f"{a}->{b}": ned(sel[b], ps) - ned(sel[a], ps) for a, b in (("greedy", "samebars"), ("greedy", "top1"), ("top1", "samebars"), ("greedy", "strict"))})
    ci = {}
    for k in draws[0]:
        d = sorted(x[k] for x in draws)
        ci[k] = [d[49], d[1949]]
    changed = {m: sum(1 for p in common if sel[m][p] is not sel["top1"][p]) for m in ("samebars", "strict")}
    better = {m: sum(1 for p in common if sel[m][p] is not sel["top1"][p] and sel[m][p]["ed"] < sel["top1"][p]["ed"]) for m in ("samebars", "strict")}
    worse = {m: sum(1 for p in common if sel[m][p] is not sel["top1"][p] and sel[m][p]["ed"] > sel["top1"][p]["ed"]) for m in ("samebars", "strict")}
    res["starts"][s] = {"lines": len(common), "songs": len(S), "ned": {m: ned(sel[m], common) for m in METHODS},
                        "edits": {m: sum(sel[m][p]["ed"] for p in common) for m in METHODS},
                        "delta": {k: ned(sel[k.split("->")[1]], common) - ned(sel[k.split("->")[0]], common) for k in ci}, "ci95": ci,
                        "changed_vs_top1": changed, "fewer_edits": better, "more_edits": worse, "checks": checks}
# mean over starts with a joint song bootstrap
if len(STARTS) > 1:
    common = sorted(set.intersection(*[set(c) for _, c in allsel.values()]))
    songs = defaultdict(list)
    for p in common:
        songs[MAN[p]["song"]].append(p)
    S = sorted(songs)
    random.seed(0)
    d = []
    for _ in range(2000):
        ps = [p for g in random.choices(S, k=len(S)) for p in songs[g]]
        d.append(sum(ned(allsel[s][0]["samebars"], ps) - ned(allsel[s][0]["greedy"], ps) for s in STARTS) / len(STARTS))
    d.sort()
    res["mean_over_starts"] = {"lines": len(common), "ned": {m: sum(res["starts"][s]["ned"][m] for s in STARTS) / len(STARTS) for m in METHODS},
                               "delta_greedy_to_samebars": sum(res["starts"][s]["delta"]["greedy->samebars"] for s in STARTS) / len(STARTS),
                               "ci95_joint_song_bootstrap": [d[49], d[1949]],
                               "all_starts_same_sign": len({res["starts"][s]["delta"]["greedy->samebars"] < 0 for s in STARTS}) == 1,
                               "margin": 0.005}
json.dump(res, open(f"{ROOT}/results.json", "w"), indent=1)

L = ["# Issue #53 arm 2: bar-sum reranking on SMB dev2 (generated by aggregate.py; do not edit by hand)", "",
     f"Manifest: `{os.environ['MAN']}` (smb-dev2, paths remapped to the shared copies, image sha256 checked). "
     "Scorer: pinned efficient-musicdiff 646bef94, pooled OMR-NED, project LMX converter. Manifest scoring, no ledger row, not a result.", "",
     "| start | lines | greedy | beam-8 top-1 | bar-sum samebars (primary) | bar-sum strict | oracle best-of-8 | greedy->samebars [95% CI, by song] | changed (fewer/more edits) |",
     "|---|---|---|---|---|---|---|---|---|"]
for s in STARTS:
    r = res["starts"][s]; n = r["ned"]; c = r["ci95"]["greedy->samebars"]
    L.append(f"| {s} | {r['lines']} | {n['greedy']:.4f} | {n['top1']:.4f} | {n['samebars']:.4f} | {n['strict']:.4f} | {n['oracle']:.4f} | "
             f"{r['delta']['greedy->samebars']:+.4f} [{c[0]:+.4f}, {c[1]:+.4f}] | {r['changed_vs_top1']['samebars']} ({r['fewer_edits']['samebars']}/{r['more_edits']['samebars']}) |")
if "mean_over_starts" in res:
    m = res["mean_over_starts"]; n = m["ned"]; c = m["ci95_joint_song_bootstrap"]
    L.append(f"| mean (n={len(STARTS)}) | {m['lines']} | {n['greedy']:.4f} | {n['top1']:.4f} | {n['samebars']:.4f} | {n['strict']:.4f} | {n['oracle']:.4f} | "
             f"{m['delta_greedy_to_samebars']:+.4f} [{c[0]:+.4f}, {c[1]:+.4f}] | |")
    L += ["", f"All starts same sign: {m['all_starts_same_sign']}. Margin (issue #53): gain > {m['margin']}."]
L += ["", "Other intervals per start (song bootstrap, 2,000 draws):", ""]
for s in STARTS:
    r = res["starts"][s]
    L.append(f"- {s}: " + "; ".join(f"{k} {r['delta'][k]:+.4f} [{r['ci95'][k][0]:+.4f}, {r['ci95'][k][1]:+.4f}]" for k in r["ci95"]) + f". Checks: {json.dumps(r['checks'])}")
open(f"{ROOT}/results.md", "w").write("\n".join(L) + "\n")
print("\n".join(L))
