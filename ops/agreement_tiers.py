"""G7 tier noise for agreement-selected pseudo-labels, on a calibration set: when two teachers agree on a line, how far is
the label (the output of teacher A) from the human answer? Measured for each pair, so a correlated pair (two sizes of
one model) can be compared with an independent one.

Step 1, per pair: musicdiff between A's and B's outputs (A as reference, the same command as eval/score_calibration.py)
on lines where both have usable output -> data/calibration/teachers/pairs/<A>__<B>.jsonl (page_id, dropped, ed, numsyms;
dropped = musicdiff could not parse A's output as reference, so no pair distance, excluded and listed in the report);
skipped if already there with the same lines.
Step 2: per pair, the pair distance (ed / numsyms between A and B) against A's true per-line NED (from A's scores.jsonl):
Spearman with bootstrap CI, and the pooled true NED of A on the most-agreeing 10/25/50/100% of lines, with CIs
(bootstrap over lines, 2,000, seed 0). All pairs are judged on the lines every pair has. Output: data/reports/agreement_tiers_<set>.{json,md} (atomic).

usage: python ops/agreement_tiers.py <cal_set> <teacher_dir_A>:<teacher_dir_B> ...
"""
import json
import os
import random
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.harness import SCORE_TIMEOUT_S, _parse_csv, _usable  # noqa: E402
from ingest import store  # noqa: E402

FRACTIONS = (0.10, 0.25, 0.50, 1.00)
N_BOOT = 2000


def score_pair(a: Path, b: Path) -> dict:
    out = a.parent / "pairs" / f"{a.name}__{b.name}.jsonl"
    sa = {r["page_id"]: r for r in map(json.loads, (a / "scores.jsonl").read_text().splitlines())}
    sb = {r["page_id"]: r for r in map(json.loads, (b / "scores.jsonl").read_text().splitlines())}
    lines = sorted(p for p in sa if p in sb and not sa[p]["no_output"] and not sb[p]["no_output"]
                   and _usable(a / f"{p}.musicxml") and _usable(b / f"{p}.musicxml"))
    if out.exists():
        done = {r["page_id"]: r for r in map(json.loads, out.read_text().splitlines())}
        if sorted(done) == lines:
            return done
    with tempfile.TemporaryDirectory(dir=a.parent) as work:
        work = Path(work)
        for sub in ("gt", "pred", "out"):
            (work / sub).mkdir()
        for i, p in enumerate(lines):
            shutil.copy(a / f"{p}.musicxml", work / "gt" / f"{i}.musicxml")
            shutil.copy(b / f"{p}.musicxml", work / "pred" / f"{i}.musicxml")
        proc = subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder",
                               "gt", "--predicted_folder", "pred", "--output_folder", "out"], cwd=work,
                              capture_output=True, text=True, timeout=SCORE_TIMEOUT_S)
        if proc.returncode != 0:
            sys.exit(f"musicdiff exited {proc.returncode}: {proc.stderr[-500:]}")
        per_line = _parse_csv(work / "out" / "output.csv")
    # musicdiff drops a line whose reference (A's output) it cannot parse: kept as "dropped", counted in the report
    rows = {p: {"page_id": p, "dropped": True} if i not in per_line else
            {"page_id": p, "dropped": False, "ed": per_line[i]["ed"], "numsyms": per_line[i]["numsyms"]}
            for i, p in enumerate(lines)}
    print(out.name, "dropped by musicdiff:", [p for p in rows if rows[p]["dropped"]], flush=True)
    out.parent.mkdir(exist_ok=True)
    tmp = out.with_name(f".{out.name}.tmp")
    tmp.write_text("".join(json.dumps(r) + "\n" for r in rows.values()))
    os.replace(tmp, out)
    return rows


def ci(stat, n: int, rnd) -> list[float]:
    boots = sorted(stat([rnd.randrange(n) for _ in range(n)]) for _ in range(N_BOOT))
    return [boots[int(0.025 * N_BOOT)], boots[int(0.975 * N_BOOT)]]


def analyse(a: Path, pair: dict) -> dict:
    sa = {r["page_id"]: r for r in map(json.loads, (a / "scores.jsonl").read_text().splitlines())}
    lines = sorted(pair, key=lambda p: (pair[p]["ed"] / pair[p]["numsyms"], p))   # most agreeing first
    dist = [pair[p]["ed"] / pair[p]["numsyms"] for p in lines]
    true = [sa[p] for p in lines]
    ned = [t["ed"] / t["numsyms"] for t in true]
    rnd = random.Random(0)
    rho = lambda ix: spearmanr([dist[i] for i in ix], [ned[i] for i in ix]).statistic  # noqa: E731
    res = {"n_lines": len(lines), "spearman": {"rho": rho(range(len(lines))), "ci95": ci(rho, len(lines), rnd)},
           "top": {}}
    for f in FRACTIONS:
        k = max(1, round(f * len(lines)))
        sel = true[:k]
        pooled = lambda ix: sum(sel[i]["ed"] for i in ix) / sum(sel[i]["numsyms"] for i in ix)  # noqa: E731
        res["top"][f"{f:.2f}"] = {"lines": k, "max_pair_dist": dist[k - 1], "ned": pooled(range(k)), "ci95": ci(pooled, k, rnd)}
    return res


def main(cal_set: str, pairs: list[str]):
    out = {"cal_set": cal_set, "fractions": FRACTIONS, "pairs": {}}
    scored = [(Path(a), Path(b), score_pair(Path(a), Path(b))) for a, b in (spec.split(":") for spec in pairs)]
    common = set.intersection(*({p for p, r in s.items() if not r["dropped"]} for _, _, s in scored))   # same lines for every pair
    out["n_common_lines"] = len(common)
    out["dropped"] = {f"{a.name} vs {b.name}": sorted(p for p, r in s.items() if r["dropped"]) for a, b, s in scored}
    for a, b, s in scored:
        r = analyse(a, {p: v for p, v in s.items() if p in common})
        out["pairs"][f"{a.name} vs {b.name}"] = r
        print(a.name, b.name, json.dumps(r), flush=True)
    md = [f"# Agreement-selected labels on {cal_set}", "",
          "Label = output of the first teacher. Lines ranked by distance to the second teacher (most agreeing first); "
          "NED of the label against the human answer, pooled, 95% bootstrap CI (2,000, seed 0). "
          f"{out['n_common_lines']} lines common to every pair; dropped by musicdiff (no pair distance): "
          + "; ".join(f"{k} {len(v)}" for k, v in out["dropped"].items()) + ".", "",
          "| pair | lines | Spearman(pair distance, label NED) | " + " | ".join(f"top {f:.0%}" for f in FRACTIONS) + " |",
          "|---|---|---|" + "---|" * len(FRACTIONS)]
    for name, r in out["pairs"].items():
        s = r["spearman"]
        cells = [f"{t['ned']:.3f} ({t['ci95'][0]:.3f}-{t['ci95'][1]:.3f}), n={t['lines']}" for t in r["top"].values()]
        md.append(f"| {name} | {r['n_lines']} | {s['rho']:.3f} ({s['ci95'][0]:.3f}-{s['ci95'][1]:.3f}) | " + " | ".join(cells) + " |")
    rep = store.ROOT / "reports" / f"agreement_tiers_{cal_set}"
    for ext, text in (("json", json.dumps(out, indent=1)), ("md", "\n".join(md) + "\n")):
        tmp = rep.with_name(f".{rep.name}.{ext}.tmp")
        tmp.write_text(text)
        os.replace(tmp, rep.with_suffix("." + ext))
    print("wrote", rep.with_suffix(".md"))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
