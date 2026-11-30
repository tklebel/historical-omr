"""OMR-NED by tuplet-density bin of the true line. usage: python tuplet_share_bins.py scratch_dir"""
import json, csv, sys, numpy as np
sys.path.insert(0, "ops")
from tuplet_share_count import line_stats
S = sys.argv[1]
for name, f, setname in [("olimpic-scanned tuning", "olimpic_tuning.jsonl", "olimpic-scanned.tuning"), ("smb-dev2", "smb_dev2.jsonl", "smb-dev2.tuning")]:
    st = {json.loads(l)["id"]: line_stats(json.loads(l)["lmx"]) for l in open(f"{S}/{f}")}
    rows = [r for r in csv.DictReader(open("docs/reviews/error_atlas_lines_1130.tsv"), delimiter="\t") if r["set"] == setname]
    dens = lambda r: 100 * st[r["page_id"]]["tup"] / max(st[r["page_id"]]["notes"], 1)
    print(f"\n{name}: {len(st)} truth lines, {len(rows)} atlas rows")
    print("| model | tuplet notes /100 | n lines | mean OMR-NED | median | true notes | wrong notes | wrong % | tuplets lost |\n|---|---|---|---|---|---|---|---|---|")
    for m in ["homr-0.7.1", "musvit40k.ft.s0", "smt-beat2.agerender.s0"]:
        for lab, lo, hi in [("0", 0, 0), ("1-10", 1e-9, 10), ("11-30", 10.0001, 30), (">30", 30.0001, 1e9)]:
            sel = [r for r in rows if r["model"] == m and lo <= dens(r) <= hi]
            if not sel: print(f"| {m} | {lab} | 0 |"); continue
            ned = np.array([float(r["omr_ned"]) for r in sel]); tn = sum(int(r["true_notes"]) for r in sel); tw = sum(int(r["true_notes_wrong"]) for r in sel)
            print(f"| {m} | {lab} | {len(sel):,} | {ned.mean():.4f} | {np.median(ned):.4f} | {tn:,} | {tw:,} | {100*tw/tn:.1f} | {sum(int(r['tuplet_lost']) for r in sel):,} |")
