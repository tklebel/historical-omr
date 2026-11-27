"""One-off (2026-11-27, T209): write a Verdict comment with ledger numbers on finished experiment issues, close them;
write a 'state today' comment on the issues that stay open. usage: python ops/issue_verdicts.py [--go]"""
import json, re, statistics as st, subprocess, sys
from pathlib import Path

P = Path(__file__).resolve().parent.parent
go = "--go" in sys.argv
led = [json.loads(l) for l in (P / "data/eval/tuning_ledger.jsonl").read_text().splitlines() if l]
led = [r for r in led if r.get("omr_ned") is not None]


def stat(rx):
    v = [r["omr_ned"] for r in led if re.fullmatch(rx, r["model"])]
    hs = sorted({r["harness_hash"] for r in led if re.fullmatch(rx, r["model"])})
    return f"{st.mean(v):.4f} (sd {st.stdev(v):.4f}, n={len(v)}, range {min(v):.4f}-{max(v):.4f}; hash {', '.join(hs)})" if len(v) > 1 else (f"{v[0]:.4f} (n=1; hash {', '.join(hs)})" if v else "no ledger row")

T = "OLiMPiC scanned, tuning part, 1,396 lines, OMR-NED, lower is better; not audited"
close = {
 35: f"Written after the fact on 2026-11-27 from data/eval/tuning_ledger.jsonl. Test: {T}.\n- SMT LMX, 256,000 steps (smt.matched.lmx.256k): {stat('smt.matched.lmx.256k')}\n- 7B LMX, decoded at batch 4 (vlm.a3.lmx.bs4): {stat('vlm.a3.lmx.bs4')}\n- Verdict: with about equal compute the 7B mean is lower than the SMT mean by {st.mean([r['omr_ned'] for r in led if r['model']=='smt.matched.lmx.256k'])-st.mean([r['omr_ned'] for r in led if r['model']=='vlm.a3.lmx.bs4']):.4f}, smaller than the SMT start-to-start range, so no clear winner at n=3 each. Budget actuals: not recorded here.",
 36: f"Written after the fact on 2026-11-27 from the ledger. Test: {T}.\n- Zeus as released, current-code lenient scoring (zeus-olimpic-1.0.lenient): {stat('zeus-olimpic-1.0.lenient')}; first scored under the old hash (zeus-olimpic-1.0): {stat('zeus-olimpic-1.0')}\n- Our SMT LMX 40,000 steps, 8,000 lines: 0.3376 (n=5), from STATE.md 2026-11-07 (not in the ledger).\n- Verdict: Zeus is better than that SMT row by about 0.09. Zeus is the competitor bar on this set.",
 37: f"Written after the fact on 2026-11-27 from the ledger. Test: {T}. 8,000 training lines, 40,000 steps.\n- kern (f2.kern.v226): {stat('f2.kern.v226')}\n- kern then LMX (f2.kernlmx.407): {stat('f2.kernlmx.407')}\n- kern + separator + LMX (f2.both.407): {stat('f2.both.407')}\n- LMX (format2.olimpic8k.lmx.lenient): {stat('format2.olimpic8k.lmx.lenient')}\n- Verdict: ordering by mean is shown above; the random-start spread is the sd in each line.",
 38: f"Written after the fact on 2026-11-27 from the ledger. Test: {T}. 256,000 steps.\n- kern (f3.256k.kern): {stat('f3.256k.kern')}\n- kern then LMX (f3.256k.kernlmx): {stat('f3.256k.kernlmx')}\n- kern + separator + LMX (f3.256k.both): {stat('f3.256k.both')}\n- LMX control (smt.matched.lmx.256k): {stat('smt.matched.lmx.256k')}\n- Verdict: ordering by mean is shown above; the random-start spread is the sd in each line.",
 39: f"Written after the fact on 2026-11-27 from the ledger. Same 1,396 tuning lines, same model, three decode settings: old loop bf16 {stat('bench-dec3-oldbf16')}; new loop bf16 {stat('bench-dec3-newbf16')}; new loop fp32 {stat('bench-dec3-newfp32')}.\n- Verdict: the new decode changes the score by 0.0013 (bf16 against bf16) and fp32 by 0.0043 against it; scored decodes use fp32 from L-2026-11-18-a. Speed: see docs/SPEED_20261116.md. Not a token-by-token equality test on all lines.",
}
state = {
 42: "State 2026-11-27: round A is scored except S4 (7B at height 512; decode resume job 228988 pending); S2 void; S1b starts 1 and 2 (jobs 229208, 229209) and the S2 rerun (229210) pending in the Linz idle queue. Numbers: docs/EXPERIMENTS.md and STATE.md top block. Stays open.",
 28: "State 2026-11-27: no run named for this issue is in the score ledger or in data/runs today (ops/experiments_table.py). Related runs are in the rows of docs/EXPERIMENTS.md. Stays open as not finished; nobody is running it.",
 31: "State 2026-11-27: no run for this issue is in the score ledger or data/runs. Page-classifier files exist in data/pagecls. Stays open as planned; nobody is running it.",
 32: "State 2026-11-27: no run for this issue is in the score ledger or data/runs. Stays open as planned; nobody is running it.",
 33: "State 2026-11-27: no run for this issue is in the score ledger or data/runs. The scan-damage question is now tested in round A (issue #42, S1 and S1b). Stays open as planned.",
 34: "State 2026-11-27: not run as one table. Stage 2 runs are in issues #37, #38 and #42. Stays open as planned.",
 40: "State 2026-11-27: no score row and no run folder for this issue. Stays open as planned; nobody is running it.",
 41: "State 2026-11-27: the rule was written and T163 measured on 200 scan pages (DECISIONS.md, D-2026-11-24 entry); the training arms (3 x 3 starts) have not started. Stays open as planned.",
 19: "State 2026-11-27: blocked, not run (HF access for SMT++ Mozarteum not granted). Stays open.",
 21: "State 2026-11-27: blocked, not run (HF access and code for Legato 2 not available). Stays open.",
 23: "State 2026-11-27: not started. Stays open as a fallback only.",
 26: "State 2026-11-27: blocked, not run (rokot needs a system detector). Stays open.",
 49: "State 2026-11-27: stage 1 (6 epochs) done, epoch-6 transformer scored on 200 lines (0.1438) and all 1,396 lines (0.2159) with the released staff and segmentation nets; epoch 7-12 jobs 228993/228994 and the clean segnet job 229205 pending. Stays open: the fully clean number is not measured.",
}
for n, b in {**close, **state}.items():
    print(f"--- #{n} {'CLOSE' if n in close else 'comment'}\n{b[:400]}")
    if go:
        subprocess.run(["gh", "issue", "comment", str(n), "--body", ("Verdict. " if n in close else "") + b], cwd=P, check=True, capture_output=True)
        if n in close:
            subprocess.run(["gh", "issue", "close", str(n)], cwd=P, check=True, capture_output=True)
