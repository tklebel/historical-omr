"""G11: the results table and SOTA statement, generated from stored results only.

Inputs
- data/eval/results/<model>/<set>.<tier>[.<seed>].json   (written by eval/harness.py)
- eval/competitors.jsonl  {"eval_set", "competitor", "ned", "kind": reproduced|quoted, "source"}
  (reproduced competitors also have their own results/<competitor>/ files; then the comparison is paired)
- eval/eval_sets.jsonl {"eval_set"} — every usable eval set; one with no competitor row is a
  "no competitor listed" cell and blocks the claim.
- A competitor of kind "reproduced" is a bar only if data/eval/baselines.jsonl holds a `reproduced` gate verdict
  for it (the latest one counts); a "quoted" row whose pair has a `reproduced` verdict is a disagreement too.
  Any disagreement between the two files refuses the claim, naming the pair.
- Our result, and a reproduced competitor's, must carry the current harness_hash; otherwise the cell is refused
  and the refusal names the hashes.
- A claim is refused if any (eval_set, competitor) row that ever existed in the git history of
  eval/competitors.jsonl is now missing, or if its published number or kind was ever different (edited),
  committed or not.
- eval/unusable_sets.jsonl {"eval_set", "date", "reason"} — valid only if the git commit that first added
  the entry predates the first baseline run recorded in data/eval/baselines.jsonl. The "date" text is
  ignored; an uncommitted entry, or no baselines.jsonl, means none is accepted.

Per (eval set x competitor): win if the 95% CI of our NED minus theirs is entirely below 0, loss if entirely
above, tie otherwise, "not run" if we have no result. "Beats every competitor on every set" is printed only
when every cell is a win.

usage: python eval/claims.py <our_model> <tier>   -> prints markdown, writes data/eval/CLAIMS.md
"""
import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.harness import DATA, harness_hash, paired_bootstrap  # noqa: E402

PROJECT = Path(__file__).resolve().parent.parent
COMPETITORS = Path(os.environ.get("OMR_COMPETITORS", PROJECT / "eval" / "competitors.jsonl"))
EVAL_SETS = Path(os.environ.get("OMR_EVAL_SETS", PROJECT / "eval" / "eval_sets.jsonl"))
UNUSABLE = Path(os.environ.get("OMR_UNUSABLE", PROJECT / "eval" / "unusable_sets.jsonl"))


def _jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def _result(model: str, eval_set: str, tier: str) -> dict | None:
    p = DATA / "eval" / "results" / model / f"{eval_set}.{tier}.json"
    return json.loads(p.read_text()) if p.exists() else None


def _git_added_rows(path: Path) -> list[tuple[datetime, dict]]:
    """(commit time, row) for every jsonl line ever added to `path` in git, oldest commit first."""
    log = subprocess.run(["git", "log", "--reverse", "-p", "--format=COMMIT %cI", "--no-color", "--", path.name],
                         cwd=path.parent, capture_output=True, text=True, check=True).stdout
    out, when = [], None
    for line in log.splitlines():
        if line.startswith("COMMIT "):
            when = datetime.fromisoformat(line[7:])
        elif line.startswith("+") and not line.startswith("+++") and line[1:].strip():
            out.append((when, json.loads(line[1:])))
    return out


def valid_unusable() -> dict[str, dict]:
    runs = _jsonl(DATA / "eval" / "baselines.jsonl")
    if not runs or not _jsonl(UNUSABLE):
        return {}
    first_run = min(datetime.fromisoformat(r["at"]) for r in runs)
    first_commit = {}
    for when, row in _git_added_rows(UNUSABLE):
        first_commit.setdefault(row["eval_set"], when)
    return {u["eval_set"]: u for u in _jsonl(UNUSABLE)
            if u["eval_set"] in first_commit and first_commit[u["eval_set"]] < first_run and (u.get("reason") or "").strip()}


def removed_rows() -> list[tuple[str, str]]:
    """(eval_set, competitor) pairs that were ever added to competitors.jsonl in git and are now missing."""
    ever = {(row["eval_set"], row["competitor"]) for _, row in _git_added_rows(COMPETITORS)}
    now = {(c["eval_set"], c["competitor"]) for c in _jsonl(COMPETITORS)}
    return sorted(ever - now)


def edited_rows() -> list[tuple[str, str]]:
    """Pairs whose published ned or kind was ever different, in any commit or in the working file."""
    seen: dict[tuple[str, str], set] = {}
    for row in [r for _, r in _git_added_rows(COMPETITORS)] + _jsonl(COMPETITORS):
        seen.setdefault((row["eval_set"], row["competitor"]), set()).add((row["ned"], row["kind"]))
    return sorted(k for k, v in seen.items() if len(v) > 1)


def gate_disagreement(c: dict, baselines: list[dict]) -> str | None:
    verdicts = [b for b in baselines if b.get("model") == c["competitor"] and b.get("eval_set") == c["eval_set"]]
    status = max(verdicts, key=lambda b: b["at"])["status"] if verdicts else None
    where = f"{c['eval_set']}/{c['competitor']}"
    if c["kind"] == "reproduced" and status != "reproduced":
        return f"{where}: competitors.jsonl says reproduced but baselines.jsonl has {status or 'no verdict'}"
    if c["kind"] == "quoted" and status == "reproduced":
        return f"{where}: competitors.jsonl says quoted but baselines.jsonl has a reproduced verdict"
    return None


def cells(model: str, tier: str) -> list[dict]:
    unusable = valid_unusable()
    baselines = _jsonl(DATA / "eval" / "baselines.jsonl")
    current = harness_hash()
    competitors = [c for c in _jsonl(COMPETITORS) if c["eval_set"] not in unusable]
    listed = {c["eval_set"] for c in competitors}
    out = [dict(eval_set=e["eval_set"], competitor="(none listed)", kind="-", ned=None, source="-",
                ours=None, verdict="no competitor listed")
           for e in _jsonl(EVAL_SETS) if e["eval_set"] not in unusable and e["eval_set"] not in listed]
    for c in competitors:
        ours = _result(model, c["eval_set"], tier)
        cell = dict(c, ours=None, verdict="not run")
        theirs = _result(c["competitor"], c["eval_set"], tier) if c["kind"] == "reproduced" else None
        refusal = gate_disagreement(c, baselines)
        if refusal:
            cell.update(verdict="refused", refusal=refusal)
        elif ours and any(r is not None and r.get("harness_hash") != current for r in (ours, theirs)):
            cell.update(verdict="refused", refusal=f"{c['eval_set']}: harness hash differs: ours "
                        f"{ours.get('harness_hash')}, {c['competitor']} {theirs and theirs.get('harness_hash')}, "
                        f"current {current}")
        elif ours:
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
        lines.append(f"| {c['eval_set']} | {c['competitor']} | {c['kind']} | {'-' if c['ned'] is None else format(c['ned'], '.4f')} | {ours} | "
                     f"{c.get('n_pages', '-')} | {c.get('n_seeds', '-')} | {c['verdict']} | {c['source']} |")
    verdicts = [c["verdict"] for c in cs]
    removed, edited = removed_rows(), edited_rows()
    refusals = [c["refusal"] for c in cs if c.get("refusal")]
    if edited:
        claim = ("NO CLAIM: published competitor numbers edited (git history or working file): " +
                 ", ".join(f"{e}/{c}" for e, c in edited))
    elif removed:
        claim = ("NO CLAIM: competitor rows removed from git history of competitors.jsonl: " +
                 ", ".join(f"{e}/{c}" for e, c in removed))
    elif refusals:
        claim = "NO CLAIM: refused: " + "; ".join(refusals)
    elif cs and all(v == "win" for v in verdicts):
        claim = "CLAIM: beats every listed competitor on every usable eval set."
    else:
        claim = (f"NO SOTA CLAIM: {verdicts.count('win')} win, {verdicts.count('tie')} tie, "
                 f"{verdicts.count('loss')} loss, {verdicts.count('not run')} not run, "
                 f"{verdicts.count('no competitor listed')} no competitor listed, of {len(cs)} cells.")
    excluded = valid_unusable()
    lines += ["", claim, "", "Sets excluded as unusable (committed before the first baseline run): " +
              (", ".join(f"{k} ({v['date']}: {v['reason']})" for k, v in excluded.items()) or "none")]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = render(sys.argv[1], sys.argv[2])
    (DATA / "eval").mkdir(parents=True, exist_ok=True)
    (DATA / "eval" / "CLAIMS.md").write_text(text)
    print(text)
