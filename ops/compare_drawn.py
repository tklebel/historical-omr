"""Clean drawn pictures against the scans, same lines, same models (2026-11-30). usage: python ops/compare_drawn.py
Compare each round C start on the clean drawn pictures (olimpic-drawn) with the same start on the scans (olimpic-scanned), same 1,392 lines.
Reads the per-page result files the frozen scorer wrote; computes nothing new about the scores themselves."""
import json, glob, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "data/eval/results"
starts = [("s0", R / "beat2.agerender/olimpic-scanned.tuning.json", R / "beat.agerender.drawn/olimpic-drawn.tuning.json"),
          ("s1", R / "beat3.agerender/olimpic-scanned.tuning.s1.json", R / "beat.agerender.drawn/olimpic-drawn.tuning.s1.json"),
          ("s2", R / "beat3.agerender/olimpic-scanned.tuning.s2.json", R / "beat.agerender.drawn/olimpic-drawn.tuning.s2.json")]

def pages(f):
    d = json.load(open(f))
    return d, {p["page_id"]: p for p in d["pages"]}

def pooled(ps):   # numsyms is already the symbol count of truth and prediction together (checked: reproduces the ledger 0.1967)
    return sum(p["ed"] for p in ps) / sum(p["numsyms"] for p in ps)

print("| start | scanned, 1,396 lines (ledger) | scanned, same 1,392 lines | clean drawn, 1,392 lines | gap scan minus drawn | drawn hash |")
print("|---|---|---|---|---|---|")
errs = {"scanned": collections.Counter(), "drawn": collections.Counter()}
perline = []
for name, fs, fd in starts:
    if not fd.exists():
        print(f"| {name} | missing drawn result | | | | |"); continue
    ds, ps = pages(fs); dd, pd = pages(fd)
    common = sorted(set(ps) & set(pd))
    assert len(common) == 1392, len(common)
    a = pooled([ps[p] for p in common]); b = pooled([pd[p] for p in common])
    print(f"| {name} | {ds['omr_ned']:.4f} | {a:.4f} | {b:.4f} | {a - b:+.4f} | {dd['harness_hash'][:8]} |")
    for p in common:
        errs["scanned"].update(ps[p]["errors"]); errs["drawn"].update(pd[p]["errors"])
        ns = ps[p]["ed"] / ps[p]["numsyms"]; nd = pd[p]["ed"] / pd[p]["numsyms"]
        perline.append((name, p, ns, nd, ps[p]["gt_numsyms"]))

n = len(perline)
if n:
    both_bad = sum(1 for _, _, s, d, _ in perline if s > 0.3 and d > 0.3)
    scan_only = sum(1 for _, _, s, d, _ in perline if s > 0.3 and d <= 0.3)
    drawn_worse = sum(1 for _, _, s, d, _ in perline if d > s + 0.05)
    print(f"\nLines (over all starts, {n} line-starts) with per-line NED above 0.3: on both pictures {both_bad}, on the scan only {scan_only}; drawn worse than scan by more than 0.05: {drawn_worse}")
    # by length third
    lens = sorted(g for *_, g in perline); t1, t2 = lens[n // 3], lens[2 * n // 3]
    for lab, lo, hi in (("short", 0, t1), ("middle", t1, t2), ("long", t2, 10**9)):
        sub = [(s, d) for _, _, s, d, g in perline if lo <= g < hi]
        print(f"  {lab} third (truth symbols {lo}-{hi}): mean per-line NED scan {sum(s for s, _ in sub)/len(sub):.4f}, drawn {sum(d for _, d in sub)/len(sub):.4f}, n={len(sub)}")
    print("\nTop error types, summed over the 3 starts (scanned -> drawn):")
    for k, v in errs["scanned"].most_common(12):
        print(f"  {k}: {v} -> {errs['drawn'][k]}")
