"""G11: the results table and SOTA statement, generated from stored results only.

Inputs
- data/eval/results/<model>/<set>.<tier>[.<seed>].json   (written by eval/harness.py)
- eval/competitors.jsonl  {"eval_set", "competitor", "ned", "kind": reproduced|quoted, "source"}
  (reproduced competitors also have their own results/<competitor>/ files; then the comparison is paired)
- eval/unusable_sets.jsonl {"eval_set", "date", "reason"} — valid only if dated before the first baseline
  run recorded in data/eval/baselines.jsonl.

Per (eval set x competitor): win if the 95% CI of our NED minus theirs is entirely below 0, loss if entirely
above, tie otherwise, "not run" if we have no result. "Beats every competitor on every set" is printed only
when every cell is a win.

usage: python eval/claims.py <our_model> <tier>   -> prints markdown, writes data/eval/CLAIMS.md
"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.harness import DATA, bootstrap_ci, paired_bootstrap  # noqa: E402

PROJECT = Path(__file__).resolve().parent.parent
COMPETITORS = Path(os.environ.get("OMR_COMPETITORS", PROJECT / "eval" / "competitors.jsonl"))
UNUSABLE = Path(os.environ.get("OMR_UNUSABLE", PROJECT / "eval" / "unusable_sets.jsonl"))


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def _result(model: str, eval_set: str, tier: str) -> dict | None:
    p = DATA / "eval" / "results" / model / f"{eval_set}.{tier}.json"
    return json.loads(p.read_text()) if p.exists() else None


def valid_unusable() -> dict[str, dict]:
    runs = _jsonl(DATA / "eval" / "baselines.jsonl")
    first_run = min((r["at"] for r in runs), default="9999")
    return {u["eval_set"]: u for u in _jsonl(UNUSABLE) if u["date"] < first_run[:10] and u.get("reason")}


def cells(model: str, tier: str) -> list[dict]:
    unusable = valid_unusable()
    out = []
    for c in _jsonl(COMPETITORS):
        if c["eval_set"] in unusable:
            continue
        ours = _result(model, c["eval_set"], tier)
        cell = dict(c, ours=None, verdict="not run")
        if ours:
            theirs = _result(c["competitor"], c["eval_set"], tier) if c["kind"] == "reproduced" else None
            if theirs:
                pb = paired_bootstrap(ours, theirs)
                lo, hi = pb["ci95"]
            else:  # quoted number: compare our CI against their point
                lo, hi = (x - c["ned"] for x in ours["ci95"])
            cell.update(ours=ours["omr_ned"], ours_ci=ours["ci95"], n_pages=ours["n_pages"],
                        n_seeds=ours["n_seeds"], verdict="win" if hi < 0 else "loss" if lo > 0 else "tie")
        out.append(cell)
    return out


def render(model: str, tier: str) -> str:
    cs = cells(model, tier)
    lines = [f"# Claim table: {model}, tier {tier} (generated; do not edit)", "",
             "| eval set | competitor | kind | theirs | ours (95% CI) | pages | seeds | verdict | source |",
             "|---|---|---|---|---|---|---|---|---|"]
    for c in cs:
        ours = f"{c['ours']:.4f} ({c['ours_ci'][0]:.4f}-{c['ours_ci'][1]:.4f})" if c["ours"] is not None else "-"
        lines.append(f"| {c['eval_set']} | {c['competitor']} | {c['kind']} | {c['ned']:.4f} | {ours} | "
                     f"{c.get('n_pages', '-')} | {c.get('n_seeds', '-')} | {c['verdict']} | {c['source']} |")
    verdicts = [c["verdict"] for c in cs]
    if cs and all(v == "win" for v in verdicts):
        claim = "CLAIM: beats every listed competitor on every usable eval set."
    else:
        claim = (f"NO SOTA CLAIM: {verdicts.count('win')} win, {verdicts.count('tie')} tie, "
                 f"{verdicts.count('loss')} loss, {verdicts.count('not run')} not run, of {len(cs)} cells.")
    excluded = valid_unusable()
    lines += ["", claim, "", "Sets excluded as unusable (dated before the first baseline run): " +
              (", ".join(f"{k} ({v['date']}: {v['reason']})" for k, v in excluded.items()) or "none")]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = render(sys.argv[1], sys.argv[2])
    (DATA / "eval").mkdir(parents=True, exist_ok=True)
    (DATA / "eval" / "CLAIMS.md").write_text(text)
    print(text)
