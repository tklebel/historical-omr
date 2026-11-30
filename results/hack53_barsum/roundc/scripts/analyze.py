"""#53 arms 1 and 4 (round C, OLiMPiC scanned tuning): greedy vs beam-8 bar-sum rerank per start, n=3 mean, tuplet splits,
win-rule check, per-line consensus. Writes results.json and results.md (protocol section 10: no typed numbers).
Usage: analyze.py <work_dir> <out_dir>   (work_dir holds <run>/{greedy.jsonl,greedy_scored.jsonl,beam8_scored.jsonl} and consensus_pairs.jsonl)"""
import json, random, sys
from collections import defaultdict
from pathlib import Path
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from sel_common import load_scored, selections, pooled

W, OUT = Path(sys.argv[1]), Path(sys.argv[2])
RUNS = [("s0", "beat2.agerender.s0", 0.19666305), ("s1", "beat3.agerender.s1", 0.19975645), ("s2", "beat3.agerender.s2", 0.21642016)]
MAN = [json.loads(l) for l in open("/data/nfs/datasets/historical-omr/eval/olimpic-scanned/manifest.jsonl")]
MAN = {r["page_id"]: r for r in MAN if r["tier"] == "tuning"}
STORED = "/data/nfs/tims/historical-omr-errors/smt_pred/{}.jsonl"
TUP = {p for p, r in MAN.items() if "<time-modification" in open(r["gt"]).read()}
NOTUP = set(MAN) - TUP
SPLITS = {"all": set(MAN), "with tuplets": TUP, "without tuplets": NOTUP}
B, SEED, MARGIN = 2000, 0, 0.005

res = {"n_lines": len(MAN), "n_tuplet_lines": len(TUP), "n_no_tuplet_lines": len(NOTUP), "bootstrap": {"resamples": B, "seed": SEED, "unit": "song"},
       "margin": MARGIN, "starts": {}}
G, R = {}, {}
for tag, run, stored_ned in RUNS:
    d = W / run
    stored = {json.loads(l)["page_id"]: json.loads(l)["lmx"] for l in open(STORED.format(run))}
    redec = {json.loads(l)["page_id"]: json.loads(l)["lmx"] for l in open(d / "greedy.jsonl")}
    exact = sum(1 for p in MAN if redec.get(p) == stored.get(p))
    gby, gbad = load_scored(d / "greedy_scored.jsonl")
    g = {p: v[0] for p, v in gby.items()}
    bby, bbad = load_scored(d / "beam8_scored.jsonl")
    sel = selections(bby)
    G[tag], R[tag] = g, sel["samebars"]
    st = {"run": run, "stored_ned": stored_ned,
          "validity": {"greedy_lines": len(g), "beam_lines": len(bby), "hyps_per_line_min": min(len(v) for v in bby.values()),
                       "score_errors": len(gbad) + len(bbad), "greedy_exact_match_vs_stored": exact,
                       "greedy_ned_redecoded": pooled(g), "greedy_ned_minus_stored": pooled(g) - stored_ned,
                       "conversion_failures": {"greedy": sum(1 for h in g.values() if not h["ok"]),
                                               "samebars": sum(1 for h in sel["samebars"].values() if not h["ok"])}},
          "ned": {"greedy": pooled(g)} | {k: pooled(v) for k, v in sel.items()}}
    for name in ("samebars", "strict"):
        ch = [p for p in bby if sel[name][p] is not sel["top1"][p]]
        st[f"changed_{name}"] = {"lines": len(ch), "fewer_edits": sum(1 for p in ch if sel[name][p]["ed"] < sel["top1"][p]["ed"]),
                                 "more_edits": sum(1 for p in ch if sel[name][p]["ed"] > sel["top1"][p]["ed"])}
    st["ned_by_split"] = {s: {"greedy": pooled(g, sorted(ps)), "samebars": pooled(sel["samebars"], sorted(ps))} for s, ps in SPLITS.items()}
    res["starts"][tag] = st

# paired song bootstrap
songs = defaultdict(list)
for p, r in MAN.items():
    songs[r["song"]].append(p)
S = sorted(songs)
rng = random.Random(SEED)
draws = [rng.choices(S, k=len(S)) for _ in range(B)]


def ci(vals):
    v = sorted(vals); return [v[int(0.025 * B)], v[int(0.975 * B) - 1]]


boot = {}
for split, ps_set in SPLITS.items():
    per = {t: [] for t, _, _ in RUNS}; mean = []
    for dr in draws:
        ps = [p for s in dr for p in songs[s] if p in ps_set]
        ds = [pooled(R[t], ps) - pooled(G[t], ps) for t, _, _ in RUNS]
        for (t, _, _), x in zip(RUNS, ds):
            per[t].append(x)
        mean.append(sum(ds) / 3)
    pt = {t: pooled(R[t], sorted(ps_set)) - pooled(G[t], sorted(ps_set)) for t, _, _ in RUNS}
    boot[split] = {"per_start": {t: {"delta": pt[t], "ci95": ci(per[t])} for t in pt},
                   "mean": {"delta": sum(pt.values()) / 3, "ci95": ci(mean)}}
res["rerank_vs_greedy"] = boot

m = boot["all"]["mean"]
signs = [boot["all"]["per_start"][t]["delta"] < 0 for t, _, _ in RUNS]
nt = boot["without tuplets"]["mean"]
res["success"] = {"mean_gain": -m["delta"], "gain_above_margin": -m["delta"] > MARGIN, "all_starts_lower": all(signs),
                  "ci_excludes_zero": m["ci95"][1] < 0}
res["success"]["met"] = all(res["success"][k] for k in ("gain_above_margin", "all_starts_lower", "ci_excludes_zero"))
res["d_2026_11_24_condition"] = {"no_tuplet_mean_delta": nt["delta"], "ci95": nt["ci95"],
                                 "worse": nt["delta"] > 0 and nt["ci95"][0] > 0}
res["d_2026_11_24_condition"]["met"] = not res["d_2026_11_24_condition"]["worse"]
rer = [res["starts"][t]["ned"]["samebars"] for t, _, _ in RUNS]
res["win_rule_manifest_tuning"] = {"reranked_neds": rer, "mean": sum(rer) / 3, "mean_le_0.1816": sum(rer) / 3 <= 0.1816,
                                   "every_start_lt_0.2016": all(x < 0.2016 for x in rer),
                                   "label": "manifest scoring on the tuning tier, no ledger row; not a result until the owner scores it"}

# arm 4: consensus
cp = {json.loads(l)["page_id"]: json.loads(l) for l in open(W / "consensus_pairs.jsonl")}
INF = float("inf")
cons, pick = {}, defaultdict(int)
for p in MAN:
    e = cp[p]["ed"]
    tot = []
    for i in range(3):
        v = [e[f"{i}{j}"] for j in range(3) if j != i]
        tot.append(INF if any(x is None for x in v) else sum(v))
    i = min(range(3), key=lambda k: (tot[k], k))
    pick[RUNS[i][0]] += 1
    cons[p] = R[RUNS[i][0]][p]
cb = {"vs_greedy": {t: [] for t, _, _ in RUNS}, "vs_greedy_mean": [], "vs_reranked_mean": []}
for dr in draws:
    ps = [p for s in dr for p in songs[s]]
    c = pooled(cons, ps)
    gs = [pooled(G[t], ps) for t, _, _ in RUNS]; rs = [pooled(R[t], ps) for t, _, _ in RUNS]
    for (t, _, _), x in zip(RUNS, gs):
        cb["vs_greedy"][t].append(c - x)
    cb["vs_greedy_mean"].append(c - sum(gs) / 3); cb["vs_reranked_mean"].append(c - sum(rs) / 3)
cn = pooled(cons)
gm = sum(res["starts"][t]["ned"]["greedy"] for t, _, _ in RUNS) / 3
rm = sum(rer) / 3
res["consensus"] = {"ned": cn, "picks": dict(pick), "lines_missing_pairs": sum(1 for p in MAN if any(v is None for v in cp[p]["ed"].values())),
                    "vs_greedy": {t: {"delta": cn - res["starts"][t]["ned"]["greedy"], "ci95": ci(cb["vs_greedy"][t])} for t, _, _ in RUNS},
                    "vs_greedy_mean": {"delta": cn - gm, "ci95": ci(cb["vs_greedy_mean"])},
                    "vs_reranked_mean": {"delta": cn - rm, "ci95": ci(cb["vs_reranked_mean"])},
                    "by_split": {s: pooled(cons, sorted(ps)) for s, ps in SPLITS.items()}}

OUT.mkdir(parents=True, exist_ok=True)
(OUT / "results.json").write_text(json.dumps(res, indent=1))

f4 = lambda x: f"{x:.4f}"
sd = lambda x: f"{x:+.4f}"
c2 = lambda c: f"[{c[0]:+.4f}, {c[1]:+.4f}]"
L = ["# #53 round C: beam-8 bar-sum rerank vs greedy (generated by analyze.py)", "",
     f"OLiMPiC scanned tuning, {res['n_lines']} lines ({res['n_tuplet_lines']} with tuplets, {res['n_no_tuplet_lines']} without). "
     "Manifest scoring with the pinned scorer, no ledger rows. Paired song bootstrap, 2,000 resamples, seed 0.", "",
     "## Validity", "", "| start | run | greedy exact match vs stored | greedy NED re-decoded | stored | diff | beam lines | score errors | conversion failures greedy / samebars |",
     "|---|---|---|---|---|---|---|---|---|"]
for t, run, _ in RUNS:
    v = res["starts"][t]["validity"]
    L.append(f"| {t} | {run} | {v['greedy_exact_match_vs_stored']} / {res['n_lines']} | {f4(v['greedy_ned_redecoded'])} | {f4(res['starts'][t]['stored_ned'])} | "
             f"{v['greedy_ned_minus_stored']:+.5f} | {v['beam_lines']} | {v['score_errors']} | {v['conversion_failures']['greedy']} / {v['conversion_failures']['samebars']} |")
L += ["", "## OMR-NED per start", "", "| start | greedy | beam 8 top-1 | rerank samebars (primary) | rerank strict | oracle best-of-8 | lines changed (samebars): fewer / more edits |", "|---|---|---|---|---|---|---|"]
for t, _, _ in RUNS:
    n = res["starts"][t]["ned"]; c = res["starts"][t]["changed_samebars"]
    L.append(f"| {t} | {f4(n['greedy'])} | {f4(n['top1'])} | {f4(n['samebars'])} | {f4(n['strict'])} | {f4(n['oracle'])} | {c['lines']}: {c['fewer_edits']} / {c['more_edits']} |")
mean = lambda k: sum(res["starts"][t]["ned"][k] for t, _, _ in RUNS) / 3
L.append(f"| mean (n=3) | {f4(mean('greedy'))} | {f4(mean('top1'))} | {f4(mean('samebars'))} | {f4(mean('strict'))} | {f4(mean('oracle'))} | |")
L += ["", "## Rerank (samebars) minus greedy, by split", "", "| split | s0 | s1 | s2 | mean (n=3) |", "|---|---|---|---|---|"]
for s in SPLITS:
    b = boot[s]
    L.append(f"| {s} | " + " | ".join(f"{sd(b['per_start'][t]['delta'])} {c2(b['per_start'][t]['ci95'])}" for t, _, _ in RUNS)
             + f" | {sd(b['mean']['delta'])} {c2(b['mean']['ci95'])} |")
L += ["", "NED by split (greedy -> samebars): " + "; ".join(
    f"{t}: " + ", ".join(f"{s} {f4(res['starts'][t]['ned_by_split'][s]['greedy'])} -> {f4(res['starts'][t]['ned_by_split'][s]['samebars'])}" for s in SPLITS)
    for t, _, _ in RUNS)]
su, dc, wr = res["success"], res["d_2026_11_24_condition"], res["win_rule_manifest_tuning"]
L += ["", "## Pre-registered conditions", "",
      f"- Success (mean gain > {MARGIN}, all starts lower, CI excludes zero): mean gain {f4(su['mean_gain'])}, above margin {su['gain_above_margin']}, "
      f"all starts lower {su['all_starts_lower']}, CI excludes zero {su['ci_excludes_zero']} -> **met: {su['met']}**",
      f"- D-2026-11-24 (lines without tuplets not worse): mean delta {sd(dc['no_tuplet_mean_delta'])} {c2(dc['ci95'])} -> **met: {dc['met']}**",
      f"- Win rule ({wr['label']}): reranked {', '.join(f4(x) for x in wr['reranked_neds'])}, mean {f4(wr['mean'])}; "
      f"mean <= 0.1816 {wr['mean_le_0.1816']}; every start < 0.2016 {wr['every_start_lt_0.2016']}",
      "", "## Arm 4: per-line consensus of the three reranked starts", "",
      f"Consensus NED {f4(cn)} (picks {dict(pick)}; lines with a missing pair distance {res['consensus']['lines_missing_pairs']}).", "",
      "| comparison | delta | 95% CI |", "|---|---|---|"]
for t, _, _ in RUNS:
    x = res["consensus"]["vs_greedy"][t]; L.append(f"| consensus - greedy {t} | {sd(x['delta'])} | {c2(x['ci95'])} |")
for k, lab in (("vs_greedy_mean", "consensus - mean greedy"), ("vs_reranked_mean", "consensus - mean reranked")):
    x = res["consensus"][k]; L.append(f"| {lab} | {sd(x['delta'])} | {c2(x['ci95'])} |")
L += ["", "Consensus NED by split: " + ", ".join(f"{s} {f4(v)}" for s, v in res["consensus"]["by_split"].items())]
(OUT / "results.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
