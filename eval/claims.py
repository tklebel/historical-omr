"""G11: the results table and SOTA statement, generated from stored results only.

Inputs
- data/eval/results/<model>/<set>.<tier>[.<seed>].json   (written by eval/harness.py)
- eval/competitors.jsonl  {"eval_set", "competitor", "ned", "kind": reproduced|rescored|quoted, "source"}
  (reproduced and rescored competitors also have their own results/<competitor>/ files; then the comparison is paired)
- kind "rescored": the competitor's own outputs scored by our harness, for a competitor whose published number came
  from a different scorer (so our harness cannot reproduce it). It counts only if (a) the latest verdict in
  baselines.jsonl with "scorer": "own" for the pair is `reproduced` at the row's tolerance (our rerun matched the
  published number on the competitor's own scorer, written by eval/own_scorer_verdict.py), and (b) the row's ned
  equals its result file's omr_ned. Any other kind is refused.
- eval/eval_sets.jsonl {"eval_set"} — every usable eval set; one with no competitor row is a
  "no competitor listed" cell and blocks the claim.
- A competitor of kind "reproduced" is a bar only if data/eval/baselines.jsonl holds a `reproduced` gate verdict
  for it (the latest one counts); a "quoted" row whose pair has a `reproduced` verdict is a disagreement too.
  Any disagreement between the two files refuses the claim, naming the pair. Only verdicts that count are
  considered: tied to what is compared now (its gt_hash, published number, recorded competitor score
  equal those of the competitors.jsonl row and result files in use; else refused with the reason), made under the current harness hash and, for a reproduced competitor, under the tolerance fixed for
  it in competitors.jsonl ("tolerance"; editing it later is an edit of the row). Among those the latest by the
  verdict's own time ("verdict_at", else "at"; ties: later line) wins.
- A quoted ned must lie in [0, 1]; anything else (52.40 as a percent, NaN) refuses the claim.
- Result files are checked by content: model, eval_set and tier inside the file, and its page ids, must equal the
  eval manifest (data/eval/<set>/manifest.jsonl rows of that tier). A test-tier file also needs a "scored" row
  in sealed_access.jsonl for the same model, set and omr_ned. A reproduced competitor with no result file is
  refused, never compared by its quoted ned. A paired comparison needs equal `gt_hash` in both files (written by
  the harness); a file without it is refused.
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
import math
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.harness import DATA, _read_ledger, harness_hash, paired_bootstrap  # noqa: E402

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
        seen.setdefault((row["eval_set"], row["competitor"]), set()).add((row.get("ned"), row["kind"], row.get("tolerance"), json.dumps(row.get("paper_metrics"), sort_keys=True)))
    return sorted(k for k, v in seen.items() if len(v) > 1)


def _when(b: dict) -> datetime:
    return datetime.fromisoformat((b.get("verdict_at") or b["at"]).replace("Z", "+00:00"))


def verdict_binding_problem(where: str, v: dict, c: dict, ours: dict | None, theirs: dict | None) -> str | None:
    """A reproduced verdict counts only for exactly what is compared now: same GT, published number and competitor score
    as the verdict recorded. (Tolerance and harness hash are matched when the verdict is chosen.)"""
    if theirs is None:
        return None  # "reproduced but no result file" is refused separately
    same = lambda a, b: isinstance(a, (int, float)) and isinstance(b, (int, float)) and math.isclose(a, b, abs_tol=1e-9)
    gts = {v.get("gt_hash"), theirs.get("gt_hash"), *([ours.get("gt_hash")] if ours else [])}
    if None in gts or len(gts) != 1:
        return (f"{where}: reproduced verdict was made on gt_hash {v.get('gt_hash')}, result files now have "
                f"{theirs.get('gt_hash')} (competitor)" + (f" and {ours.get('gt_hash')} (ours)" if ours else "") + "; gate must be rerun")
    if not same(v.get("published"), c["ned"]):
        return f"{where}: reproduced verdict was made against published {v.get('published')}, competitors.jsonl now says {c['ned']}"
    if not same(v.get("ours"), theirs.get("omr_ned")):
        return (f"{where}: reproduced verdict recorded competitor score {v.get('ours')}, its result file now has "
                f"{theirs.get('omr_ned')}; gate must be rerun")
    return None


def _latest_verdict(c: dict, baselines: list[dict]) -> dict | None:
    verdicts = [(b, i) for i, b in enumerate(baselines) if b.get("model") == c["competitor"] and b.get("eval_set") == c["eval_set"] and "metric" not in b
                and (b.get("scorer") == "own") == (c["kind"] == "rescored")]
    if c["kind"] == "rescored":
        verdicts = [(b, i) for b, i in verdicts if b.get("tolerance") == c["tolerance"]]
    if c["kind"] == "reproduced":
        current = harness_hash()
        verdicts = [(b, i) for b, i in verdicts if b.get("harness_hash") == current and b.get("tolerance") == c["tolerance"]]
    return max(verdicts, key=lambda bi: (_when(bi[0]), bi[1]))[0] if verdicts else None


def gate_disagreement(c: dict, baselines: list[dict]) -> str | None:
    where = f"{c['eval_set']}/{c['competitor']}"
    if c["kind"] not in ("reproduced", "rescored", "quoted"):
        return f"{where}: unknown kind {c['kind']!r}"
    if c["kind"] in ("reproduced", "rescored") and c.get("tolerance") is None:
        return f"{where}: no tolerance fixed for this competitor in competitors.jsonl"
    latest = _latest_verdict(c, baselines)
    status = latest["status"] if latest else None
    if c["kind"] == "reproduced" and status != "reproduced":
        return f"{where}: competitors.jsonl says reproduced but baselines.jsonl has {status or 'no verdict at the current harness hash and fixed tolerance'}"
    if c["kind"] == "rescored" and status != "reproduced":
        return f"{where}: competitors.jsonl says rescored but baselines.jsonl has {status or 'no own-scorer verdict at the fixed tolerance'}"
    if c["kind"] == "quoted" and status == "reproduced":
        return f"{where}: competitors.jsonl says quoted but baselines.jsonl has a reproduced verdict"
    return None


def ned_problem(c: dict) -> str | None:
    ned = c["ned"]
    if not isinstance(ned, (int, float)) or not math.isfinite(ned) or not 0 <= ned <= 1:
        return f"{c['eval_set']}/{c['competitor']}: ned {ned!r} is not a fraction in [0, 1] (a percent?)"
    return None


def content_problem(r: dict, model: str, eval_set: str, tier: str) -> str | None:
    """What the file says it is must be what we are claiming: same model, set, tier and exactly the manifest's pages."""
    who = f"{eval_set}/{model} {tier}"
    if (r.get("model"), r.get("eval_set"), r.get("tier")) != (model, eval_set, tier):
        return f"{who}: file holds model {r.get('model')!r}, eval_set {r.get('eval_set')!r}, tier {r.get('tier')!r}"
    want = sorted(m["page_id"] for m in _jsonl(DATA / "eval" / eval_set / "manifest.jsonl") if m["tier"] == tier)
    got = sorted(p["page_id"] for p in r.get("pages", []))
    if not want or got != want or r.get("n_pages") != len(got):
        return f"{who}: file has {len(got)} pages (n_pages {r.get('n_pages')}), manifest has {len(want)}, or the page ids differ"
    if tier == "test" and not any(
            l.get("event") == "scored" and l.get("model") == model and l.get("eval_set") == eval_set
            and math.isclose(l.get("omr_ned", math.nan), r["omr_ned"], abs_tol=1e-9) for l in _read_ledger("test")):
        return f"{who}: no matching 'scored' row in sealed_access.jsonl"
    return None


# Reproduction in the paper's own metric (D-2026-11-09-g): a competitors.jsonl row with "paper_metrics" {metric: published value, in the
# paper's units, e.g. percent} and "tolerance" (same units) is checked against baselines.jsonl verdicts carrying
# {model, eval_set, metric, ours, theirs, tolerance, status}. Such rows are not OMR-NED cells: they never enter cells() and cannot win or lose.
def paper_status(ours: float, theirs: float, tolerance: float) -> str:
    return "reproduced" if abs(ours - theirs) <= tolerance + 1e-9 else "mismatch"


def _latest_paper_verdict(c: dict, metric: str, baselines: list[dict]) -> dict | None:
    vs = [(b, i) for i, b in enumerate(baselines) if b.get("model") == c["competitor"] and b.get("eval_set") == c["eval_set"]
          and b.get("metric") == metric and b.get("tolerance") == c["tolerance"]]
    return max(vs, key=lambda bi: (_when(bi[0]), bi[1]))[0] if vs else None


def paper_row_problem(c: dict, baselines: list[dict]) -> str | None:
    """None if the row's kind agrees with its verdicts. Status is recomputed from ours/theirs/tolerance, never read from the file."""
    where = f"{c['eval_set']}/{c['competitor']}"
    if c["kind"] not in ("reproduced", "quoted") or c.get("tolerance") is None:
        return f"{where}: a paper-metric row must be kind reproduced or quoted and carry a tolerance"
    statuses = {}
    for metric, published in c["paper_metrics"].items():
        v = _latest_paper_verdict(c, metric, baselines)
        if v is None:
            statuses[metric] = "no verdict"
        elif v.get("theirs") != published:
            statuses[metric] = f"verdict made against paper value {v.get('theirs')}, row says {published}"
        else:
            statuses[metric] = paper_status(v["ours"], v["theirs"], v["tolerance"])
    ok = all(st == "reproduced" for st in statuses.values())
    if c["kind"] == "reproduced" and not ok:
        return f"{where}: row says reproduced but verdicts are {statuses}"
    if c["kind"] == "quoted" and ok:
        return f"{where}: row says quoted but every metric is reproduced within tolerance"
    return None


def cells(model: str, tier: str) -> list[dict]:
    unusable = valid_unusable()
    baselines = _jsonl(DATA / "eval" / "baselines.jsonl")
    current = harness_hash()
    competitors = [c for c in _jsonl(COMPETITORS) if c["eval_set"] not in unusable and "paper_metrics" not in c]
    listed = {c["eval_set"] for c in competitors}
    out = [dict(eval_set=e["eval_set"], competitor="(none listed)", kind="-", ned=None, source="-",
                ours=None, verdict="no competitor listed")
           for e in _jsonl(EVAL_SETS) if e["eval_set"] not in unusable and e["eval_set"] not in listed]
    for c in competitors:
        ours = _result(model, c["eval_set"], tier)
        cell = dict(c, ours=None, verdict="not run")
        theirs = _result(c["competitor"], c["eval_set"], tier) if c["kind"] in ("reproduced", "rescored") else None
        refusal = ned_problem(c) or gate_disagreement(c, baselines)
        if not refusal and ours:
            refusal = content_problem(ours, model, c["eval_set"], tier)
            if c["kind"] in ("reproduced", "rescored"):
                refusal = refusal or (f"{c['eval_set']}/{c['competitor']}: {c['kind']} but no result file" if theirs is None
                                      else content_problem(theirs, c["competitor"], c["eval_set"], tier))
            if c["kind"] == "rescored" and theirs and not math.isclose(c["ned"], theirs["omr_ned"], abs_tol=1e-9):
                refusal = refusal or (f"{c['eval_set']}/{c['competitor']}: rescored ned {c['ned']} differs from its "
                                      f"result file {theirs['omr_ned']}")
        if refusal:
            cell.update(verdict="refused", refusal=refusal)
        elif ours and any(r is not None and r.get("harness_hash") != current for r in (ours, theirs)):
            cell.update(verdict="refused", refusal=f"{c['eval_set']}: harness hash differs: ours "
                        f"{ours.get('harness_hash')}, {c['competitor']} {theirs and theirs.get('harness_hash')}, "
                        f"current {current}")
        elif ours and theirs and (not ours.get("gt_hash") or ours.get("gt_hash") != theirs.get("gt_hash")):
            cell.update(verdict="refused", refusal=f"{c['eval_set']}/{c['competitor']}: gt_hash missing or different "
                        f"(ours {ours.get('gt_hash')}, theirs {theirs.get('gt_hash')}); scored against different ground truth")
        elif ours and theirs and c["kind"] == "reproduced" and (refusal := verdict_binding_problem(
                f"{c['eval_set']}/{c['competitor']}", _latest_verdict(c, baselines), c, ours, theirs)):
            cell.update(verdict="refused", refusal=refusal)
        elif ours and ours.get("ci95") is None:   # sealed manifest without a song column: no interval, no verdict
            cell.update(verdict="refused", refusal=f"{c['eval_set']}/{c['competitor']}: our result has no ci95 (manifest without a song column)")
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
    baselines = _jsonl(DATA / "eval" / "baselines.jsonl")
    paper_rows = [c for c in _jsonl(COMPETITORS) if "paper_metrics" in c]
    refusals += [pr for c in paper_rows if (pr := paper_row_problem(c, baselines))]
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
    claim += f" Tier: {tier}."   # a tuning- or confirm-tier claim must not read as a test-tier one (#16)
    excluded = valid_unusable()
    if paper_rows:
        lines += ["", "Reproductions in the paper's own metric (not eval sets of ours; no OMR-NED cell):"] + [
            f"- {c['eval_set']}/{c['competitor']} ({c['kind']}, tolerance {c['tolerance']}): " + "; ".join(
                f"{m} paper {pub}, ours {(_latest_paper_verdict(c, m, baselines) or {}).get('ours')}" for m, pub in c["paper_metrics"].items())
            for c in paper_rows]
    lines += ["", claim, "", "Sets excluded as unusable (committed before the first baseline run): " +
              (", ".join(f"{k} ({v['date']}: {v['reason']})" for k, v in excluded.items()) or "none")]
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    text = render(sys.argv[1], sys.argv[2])
    (DATA / "eval").mkdir(parents=True, exist_ok=True)
    (DATA / "eval" / "CLAIMS.md").write_text(text)
    print(text)
