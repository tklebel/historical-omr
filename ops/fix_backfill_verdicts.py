"""2026-11-27 (T209): give each backfilled issue a one-sentence Verdict that answers its question, from the ledger (or run-folder score files),
and fix the source line. usage: python ops/fix_backfill_verdicts.py [--go]"""
import glob, json, re, statistics as st, subprocess, sys
from pathlib import Path

P = Path(__file__).resolve().parent.parent
go = "--go" in sys.argv
led = [json.loads(l) for l in (P / "data/eval/tuning_ledger.jsonl").read_text().splitlines() if l]
L = {}
for r in led:
    if r.get("omr_ned") is not None:
        L.setdefault(r["model"], []).append(r["omr_ned"])
m = lambda k: st.mean(L[k])
f = lambda x: f"{x:.4f}"
fold = {Path(p).parent.name: json.loads(Path(p).read_text())["omr_ned"] for p in glob.glob(str(P / "data/runs/*/score.olimpic-scanned.tuning.json"))}


def grp(rx):
    v = [x for k, x in fold.items() if re.fullmatch(rx, k)]
    return f"{f(st.mean(v))} (n={len(v)})" if v else "no score"

size_lines = []
for sz in ("2k", "4k", "8k"):
    parts = [f"{fmt} {grp(rf'size\.{sz}\.{fmt}\.s\d')}" for fmt in ("kern", "lmx", "both", "kernlmx")]
    size_lines.append(f"at {sz.replace('k', ',000')} lines: " + ", ".join(parts))
V = {
 "EXP (backfilled): Does cropping": f"The crop variant of the copista-28m input lowers its error from {f(m('copista-28m-1.3.4'))} (as released, issue #24) to {f(m('copista-28m-crop'))}, and the drop-extra variant lowers it to {f(m('copista-28m-dropextra'))} (n=1 each, tuning part).",
 "EXP (backfilled): How do homr": f"homr 0.7.1 scores {f(m('homr-0.7.1'))}, homr main {f(m('homr-main'))} (trained on our test songs, so not a fair comparison) and oemer {f(m('oemer-0.1.8'))} (n=1 each, tuning part).",
 "EXP (backfilled): How much error": f"Writing the true answer in LMX and converting it back already costs {f(m('oracle.lmx-roundtrip'))}, in kern {f(m('oracle.kern-roundtrip'))} (n=1 each): that is the floor of each format on this scorer.",
 "EXP (backfilled): What do the decode": f"No conclusion was written at the time. Means over 3 starts: t0.P {f(st.mean([m('t0.P.s0'),m('t0.P.s1'),m('t0.P.s2')]))} (equals the SMT 256k control), t0.C {f(st.mean([m('t0.C.s0'),m('t0.C.s1'),m('t0.C.s2')]))}, t0.K {f(st.mean([m('t0.K.s0'),m('t0.K.s1'),m('t0.K.s2')]))}.",
 "EXP (backfilled): How do the output formats": "No conclusion was written at the time. Mean OMR-NED by format (n starts in brackets), from the score file in each run folder: " + "; ".join(size_lines) + ". Lower is better.",
 "EXP (backfilled): How do scores change": f"On the same predictions the tuplet fix changes the SMT 256k mean from {f(m('smt.matched.lmx.256k') if 'smt.matched.lmx.256k' in L else 0)} to {f(st.mean(L['smt.matched.lmx.256k.tupfix']))} (tupfix) and {f(st.mean(L['smt.matched.lmx.256k.tupfix3']))} (tupfix3), and the 7B (batch 4) mean from {f(st.mean(L['vlm.a3.lmx.bs4']))} to {f(st.mean(L['vlm.a3.lmx.bs4.tupfix']))} and {f(st.mean(L['vlm.a3.lmx.bs4.tupfix3']))}; lenient scoring moves Zeus from {f(m('zeus-olimpic-1.0'))} to {f(m('zeus-olimpic-1.0.lenient'))} (n=3 each for the SMT and the 7B).",
 "EXP (backfilled): How good is the homr": f"Not finished. So far: epoch 6 of 35 planned scores {f(m('homr-clean-s1-e6'))} on the first 200 lines and {f(m('homr-clean-s1-e6-full'))} on all 1,396 (n=1, released staff nets); epochs 7 to 12 and the retrained staff nets are queued.",
}
src_fix = {"D-2026-11-1": "DECISIONS.md D-2026-11-11 to D-2026-11-18 (tuplet and scorer entries)"}
for i in json.loads(subprocess.run(["gh", "issue", "list", "--label", "backfilled", "--state", "all", "--json", "number,title,body"], cwd=P, capture_output=True, text=True, check=True).stdout):
    key = next((k for k in V if i["title"].startswith(k)), None)
    if not key:
        continue
    body = i["body"]
    body = re.sub(r"(- Result:)[^\n]*", lambda mm: f"- Result: {V[key]}", body, count=1)
    for a, b in src_fix.items():
        body = body.replace(a + ",", b + ",")
    print(f"#{i['number']}: {V[key][:200]}")
    if go:
        subprocess.run(["gh", "issue", "edit", str(i["number"]), "--body", body], cwd=P, check=True, capture_output=True)
