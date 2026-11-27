"""Open one closed 'backfilled' issue per row of docs/experiments_map.tsv whose issue column is NEW, with numbers from the ledger.
usage: python ops/backfill_issues.py [--go]    (default: print the bodies only). Idempotent: skips a row whose title already exists.
After --go, put the printed issue numbers into docs/experiments_map.tsv (done by this script: it rewrites the NEW cells)."""
import json, re, subprocess, sys
from pathlib import Path

P = Path(__file__).resolve().parent.parent
go = "--go" in sys.argv
led = [json.loads(l) for l in (P / "data/eval/tuning_ledger.jsonl").read_text().splitlines() if l]
led = [r for r in led if r.get("omr_ned") is not None]
lines = (P / "docs/experiments_map.tsv").read_text().splitlines()
exist = {i["title"]: i["number"] for i in json.loads(subprocess.run(["gh", "issue", "list", "--state", "all", "--limit", "300", "--json", "number,title"], cwd=P, capture_output=True, text=True, check=True).stdout)}
today = "2026-11-27"
for n, l in enumerate(lines):
    if l.startswith("#") or not l:
        continue
    g = l.split("\t")
    if g[1] != "NEW":
        continue
    key, q, mrx, frx, src = g[0], g[2], g[3], g[4], g[5]
    ms = sorted({r["model"] for r in led if mrx != "-" and re.fullmatch(mrx, r["model"])})
    sc = [r for r in led if r["model"] in ms]
    fs = sorted(d.name for d in (P / "data/runs").iterdir() if d.is_dir() and frx != "-" and re.fullmatch(frx, d.name))
    commits = sorted({json.loads((P / "data/runs" / f / "manifest.json").read_text()).get("code_commit", "")[:8] for f in fs if (P / "data/runs" / f / "manifest.json").exists()} - {""})
    title = f"EXP (backfilled): {q.rstrip('?')}"[:120]
    tab = ["| model | score | test lines | scoring-code hash | scored |", "|---|---|---|---|---|"] + [
        f"| {r['model']}{(' s' + str(r['seed'])) if r.get('seed') != '' and r.get('seed') is not None else ''} | {r['omr_ned']:.4f} | {r['n_pages']} | {r['harness_hash']} | {r['scored_at'][:10]} |" for r in sorted(sc, key=lambda r: (r['model'], r['scored_at']))]
    if not sc:   # scored before the ledger existed: use the score file in each run folder
        for f in fs:
            sf = P / "data/runs" / f / "score.olimpic-scanned.tuning.json"
            if sf.exists():
                d = json.loads(sf.read_text())
                sc.append({"model": f, "seed": "", "omr_ned": d["omr_ned"], "n_pages": d["n_pages"], "harness_hash": "not in ledger (run-folder score file)", "scored_at": "?"})
        tab = ["| run folder | score | test lines | source | scored |", "|---|---|---|---|---|"] + [f"| {r['model']} | {r['omr_ned']:.4f} | {r['n_pages']} | {r['harness_hash']} | - |" for r in sorted(sc, key=lambda r: r['model'])]
    if sc:
        v = [r["omr_ned"] for r in sc]
        res = f"{min(v):.4f}" + (f" to {max(v):.4f}" if len(v) > 1 else "") + f" OMR-NED, n={len(v)} scored entries over {len(ms) or len(fs)} names, OLiMPiC scanned tuning part, scoring-code hash {', '.join(sorted({r['harness_hash'] for r in sc}))}"
    else:
        res = "no scored model in the ledger"
    body = f"""Written after the fact on {today} from {src}, data/eval/tuning_ledger.jsonl and data/runs. No hypothesis was filed before this run.

## Question
{q}

## Hypothesis
None filed before the runs.

## What ran
Run folders (data/runs): {', '.join(fs) if fs else 'none'}. Code commits recorded in the run manifests: {', '.join(commits) if commits else 'not recorded'}.

## Results (all rows of the score ledger for these models)
{chr(10).join(tab)}

## Verdict
- Result: {res}. All numbers are from the ledger; they are tuning-part scores, not audited.
- Budget actuals: not recorded in this issue.
- Artifacts: data/runs/<folder> (predictions, score files), data/eval/results/<model>/.
"""
    if not go:
        print("=====", title, "\n", body[:1500] if key == "teacher" else f"[{key}: {len(sc)} rows, {len(fs)} folders]")
        continue
    if title in exist:
        num = exist[title]
    else:
        out = subprocess.run(["gh", "issue", "create", "--title", title, "--body", body, "--label", "experiment", "--label", "backfilled"], cwd=P, capture_output=True, text=True, check=True).stdout.strip()
        num = int(out.rsplit("/", 1)[1])
        if key != "homrclean":   # still running: stays open
          subprocess.run(["gh", "issue", "close", str(num), "--comment", f"Closed: finished before this issue was written. Verdict above."], cwd=P, check=True, capture_output=True)
    g[1] = str(num)
    lines[n] = "\t".join(g)
    print(key, "->", num)
if go:
    (P / "docs/experiments_map.tsv").write_text("\n".join(lines) + "\n")
