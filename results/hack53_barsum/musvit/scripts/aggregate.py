"""Issue #53 arm 3 (MuSViT 40k): build results.json and results.md from scored hypothesis files. No typed numbers: every figure here
comes from the scored files. The rerank rule is select.py's (exec'd unchanged, as ceilings/beam/boot.py does).
Inputs in OUT (per start S in s0, s1 and set T in tuning, smb):
  greedy.S.T.scored.jsonl   batched greedy (batch 48, as predict_smt; the crew's path)
  greedy1.S.T.scored.jsonl  greedy one line per batch (no padding; matched to the per-line beam)
  beam8.S.T.scored.jsonl    all 8 beam hypotheses per line
Stored crew scores (reproduction check) are read from /data/nfs/datasets/historical-omr/eval/results/musvit40k.ft/.
Usage: aggregate.py <out_dir> <results_dir>"""
import json, random, sys
from collections import defaultdict
from pathlib import Path

OUT, RES = Path(sys.argv[1]), Path(sys.argv[2])
RES.mkdir(parents=True, exist_ok=True)
SEL = Path("/data/nfs/tims/historical-omr-errors/ceil_h53_musvit/scripts/select.py").read_text()
_ns = {}
# take expected() and validity() verbatim from select.py
src = "def expected" + SEL.split("def expected", 1)[1].split("def pooled", 1)[0]
exec("from collections import Counter, defaultdict\n" + src, _ns)
expected, validity = _ns["expected"], _ns["validity"]

MANS = {"tuning": "/data/nfs/datasets/historical-omr/eval/olimpic-scanned/manifest.jsonl",
        "smb": "/data/nfs/tims/historical-omr-errors/ceil_h53_musvit/out/smb.manifest.jsonl"}
STORED = {("s0", "tuning"): "olimpic-scanned.tuning.json", ("s1", "tuning"): "olimpic-scanned.tuning.s1.json",
          ("s0", "smb"): "smb-dev2.tuning.json", ("s1", "smb"): "smb-dev2.tuning.s1.json"}
STORED_DIR = Path("/data/nfs/datasets/historical-omr/eval/results/musvit40k.ft")


def load(p):
    rows = [json.loads(l) for l in open(p)]
    bad = [r for r in rows if "error" in r]
    return [r for r in rows if "error" not in r], bad


def pooled(sel, ps=None):
    ps = list(sel) if ps is None else ps
    ed = sum(sel[p]["ed"] for p in ps); ns = sum(sel[p]["ng"] + sel[p]["np"] for p in ps)
    return ed / ns if ns else float("nan")


def boot(a, b, songs, ps_filter=None, n=2000):
    S = list(songs); random.seed(0); d = []
    for _ in range(n):
        ps = [p for s in random.choices(S, k=len(S)) for p in songs[s] if ps_filter is None or p in ps_filter]
        if ps:
            d.append(pooled(b, ps) - pooled(a, ps))
    d.sort()
    allp = [p for s in S for p in songs[s] if ps_filter is None or p in ps_filter]
    return {"delta": pooled(b, allp) - pooled(a, allp), "ci95": [d[int(0.025 * len(d))], d[int(0.975 * len(d)) - 1]], "lines": len(allp)}


results = {}
for s in ("s0", "s1"):
    for t in ("tuning", "smb"):
        key = f"{s}.{t}"
        f_g, f_g1, f_b = OUT / f"greedy.{key}.scored.jsonl", OUT / f"greedy1.{key}.scored.jsonl", OUT / f"beam8.{key}.scored.jsonl"
        if not (f_g.exists() and f_b.exists()):
            continue
        man = {json.loads(l)["page_id"]: json.loads(l) for l in open(MANS[t])}
        g_rows, g_bad = load(f_g); g = {r["page_id"]: r for r in g_rows}
        g1 = {r["page_id"]: r for r in load(f_g1)[0]} if f_g1.exists() else None
        b_rows, b_bad = load(f_b)
        by = defaultdict(list)
        for r in b_rows:
            by[r["page_id"]].append(r)
        top1, same, strict, oracle = {}, {}, {}, {}
        for pid, hs in by.items():
            hs.sort(key=lambda h: -(h["logp"] if h["logp"] is not None else 0))
            E = expected(hs)
            for h in hs:
                h["valid"] = validity(h, E)
            top1[pid] = hs[0]
            sb = [h for h in hs if len(h["bars"]) == len(hs[0]["bars"])]
            same[pid] = max(sb, key=lambda h: (h["valid"], h["logp"]))
            strict[pid] = max(hs, key=lambda h: (h["valid"], h["logp"]))
            oracle[pid] = min(hs, key=lambda h: (h["ed"] / max(1, h["ng"] + h["np"]), h["ed"]))
        n_man = sum(1 for r in man.values() if r["tier"] == "tuning")
        stored = json.load(open(STORED_DIR / STORED[(s, t)]))
        st_ed = {p["page_id"]: p["ed"] for p in stored["pages"]}
        songs = defaultdict(list)
        for p in by:
            songs[man[p]["song"]].append(p)
        r = {"lines_manifest": n_man, "lines_greedy": len(g), "lines_beam": len(by), "beam_hyps": len(b_rows),
             "score_errors": {"greedy": len(g_bad), "beam": len(b_bad)},
             "conversion_failed": {"greedy": sum(1 for x in g.values() if not x["ok"]), "beam_top1": sum(1 for x in top1.values() if not x["ok"])},
             "stored_crew_ned": stored["omr_ned"], "greedy_b48_ned": pooled(g),
             "greedy_b48_lines_equal_stored_edits": sum(1 for p in g if st_ed.get(p) == g[p]["ed"]),
             "greedy_b1_ned": pooled(g1) if g1 else None, "beam_top1_ned": pooled(top1), "rerank_samebars_ned": pooled(same),
             "rerank_strict_ned": pooled(strict), "oracle_best_of_8_ned": pooled(oracle),
             "lines_changed_vs_top1": {"samebars": sum(1 for p in same if same[p] is not top1[p]), "strict": sum(1 for p in strict if strict[p] is not top1[p])},
             "top1_all_bars_valid": sum(1 for h in top1.values() if h["valid"] == 1.0)}
        common = set(g) & set(by)
        assert len(common) == len(by) == len(g), (key, len(common), len(by), len(g))
        r["boot_vs_greedy_b48"] = {"beam_top1": boot(g, top1, songs), "rerank_samebars": boot(g, same, songs), "rerank_strict": boot(g, strict, songs)}
        r["boot_top1_to_samebars"] = boot(top1, same, songs)
        if g1:
            r["boot_vs_greedy_b1"] = {"rerank_samebars": boot(g1, same, songs), "beam_top1": boot(g1, top1, songs)}
        if t == "tuning":
            tup = {p for p in by if "<time-modification" in open(man[p]["gt"]).read()}
            notup = set(by) - tup
            r["tuplet_split"] = {"lines_with_tuplets": len(tup), "lines_without": len(notup),
                                 "with_tuplets": {"greedy_b48": pooled(g, sorted(tup)), "samebars": pooled(same, sorted(tup)),
                                                  "boot": boot(g, same, songs, tup)},
                                 "without_tuplets": {"greedy_b48": pooled(g, sorted(notup)), "samebars": pooled(same, sorted(notup)),
                                                     "boot": boot(g, same, songs, notup)}}
        results[key] = r

# pooled view over the two starts per set
summary = {}
for t in ("tuning", "smb"):
    ks = [f"{s}.{t}" for s in ("s0", "s1") if f"{s}.{t}" in results]
    if not ks:
        continue
    d = [results[k]["boot_vs_greedy_b48"]["rerank_samebars"]["delta"] for k in ks]
    summary[t] = {"starts": len(ks), "mean_greedy_b48": sum(results[k]["greedy_b48_ned"] for k in ks) / len(ks),
                  "mean_rerank_samebars": sum(results[k]["rerank_samebars_ned"] for k in ks) / len(ks),
                  "mean_delta": sum(d) / len(d), "all_same_sign": all(x < 0 for x in d) or all(x > 0 for x in d),
                  "all_ci_exclude_zero": all(results[k]["boot_vs_greedy_b48"]["rerank_samebars"]["ci95"][1] < 0
                                             or results[k]["boot_vs_greedy_b48"]["rerank_samebars"]["ci95"][0] > 0 for k in ks)}
json.dump({"per_run": results, "summary": summary}, open(RES / "results.json", "w"), indent=1)

f4 = lambda x: "-" if x is None else f"{x:.4f}"
ci = lambda b: f"{b['delta']:+.4f} [{b['ci95'][0]:+.4f}, {b['ci95'][1]:+.4f}]"
L = ["# Issue #53 arm 3: bar-sum reranking on MuSViT 40k (generated by aggregate.py; do not edit by hand)", "",
     "OMR-NED, lower is better; pinned scorer (efficient-musicdiff 646bef94) via score_hyps.py; manifest scoring, no ledger rows. n=1 per row.", "",
     "| run | set | lines | stored (crew) | greedy b48 | greedy b1 | beam top-1 | rerank samebars | rerank strict | oracle best-of-8 | changed (samebars) |",
     "|---|---|---|---|---|---|---|---|---|---|---|"]
for k, r in results.items():
    s, t = k.split(".")
    L.append(f"| musvit40k.ft.{s} | {t} | {r['lines_beam']} | {f4(r['stored_crew_ned'])} | {f4(r['greedy_b48_ned'])} | {f4(r['greedy_b1_ned'])} | "
             f"{f4(r['beam_top1_ned'])} | {f4(r['rerank_samebars_ned'])} | {f4(r['rerank_strict_ned'])} | {f4(r['oracle_best_of_8_ned'])} | {r['lines_changed_vs_top1']['samebars']} |")
L += ["", "Reproduction: lines whose batched-greedy edit count equals the crew's stored per-line edits:", ""]
for k, r in results.items():
    L.append(f"- {k}: {r['greedy_b48_lines_equal_stored_edits']} of {r['lines_greedy']}; conversion failures greedy {r['conversion_failed']['greedy']}, beam top-1 {r['conversion_failed']['beam_top1']}")
L += ["", "Paired song-bootstrap (2,000 resamples by song), change in OMR-NED, 95% interval:", "",
      "| run | set | greedy b48 -> beam top-1 | greedy b48 -> rerank samebars | beam top-1 -> rerank samebars | greedy b1 -> rerank samebars |", "|---|---|---|---|---|---|"]
for k, r in results.items():
    s, t = k.split(".")
    gb1 = ci(r["boot_vs_greedy_b1"]["rerank_samebars"]) if "boot_vs_greedy_b1" in r else "-"
    L.append(f"| {s} | {t} | {ci(r['boot_vs_greedy_b48']['beam_top1'])} | {ci(r['boot_vs_greedy_b48']['rerank_samebars'])} | {ci(r['boot_top1_to_samebars'])} | {gb1} |")
L += ["", "Tuning lines split by tuplets in the truth (greedy b48 -> rerank samebars; D-2026-11-24 condition: lines without tuplets must not get worse):", "",
      "| run | lines with tuplets: greedy -> rerank, change [CI] | lines without: greedy -> rerank, change [CI] |", "|---|---|---|"]
for k, r in results.items():
    if "tuplet_split" in r:
        a, b = r["tuplet_split"]["with_tuplets"], r["tuplet_split"]["without_tuplets"]
        L.append(f"| {k.split('.')[0]} | {r['tuplet_split']['lines_with_tuplets']} lines: {f4(a['greedy_b48'])} -> {f4(a['samebars'])}, {ci(a['boot'])} | "
                 f"{r['tuplet_split']['lines_without']} lines: {f4(b['greedy_b48'])} -> {f4(b['samebars'])}, {ci(b['boot'])} |")
L += ["", "Over the two starts (rule from the #53 plan: mean gain > 0.005, all starts same sign, every CI excludes zero):", ""]
for t, v in summary.items():
    L.append(f"- {t}: starts {v['starts']}, mean greedy b48 {v['mean_greedy_b48']:.4f} -> mean rerank {v['mean_rerank_samebars']:.4f}, "
             f"mean change {v['mean_delta']:+.4f}, same sign {v['all_same_sign']}, all CIs exclude zero {v['all_ci_exclude_zero']}")
(RES / "results.md").write_text("\n".join(L) + "\n")
print("\n".join(L))
