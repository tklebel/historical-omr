"""G7 teacher error correlation on a calibration set (issue #27), from the per-line scores eval/score_calibration.py
wrote for each teacher. Per pair of teachers, over lines where both produced output:
- phi of per-line error indicators (eval.calibrate.error_correlation) for "any wrong note" and for every musicdiff
  error category present on >= MIN_LINES lines for each of the two teachers;
- Spearman correlation of per-line NED (ed / numsyms).
Each with a bootstrap 95% CI over lines (N_BOOT resamples, seed 0). Lines without output are counted per teacher.
Output: data/reports/teacher_correlation_<set>.json and .md (atomic).

usage: python ops/teacher_correlation.py <calibration set> <teacher_dir> <teacher_dir> [...]
"""
import itertools
import json
import random
import sys
from pathlib import Path

from scipy.stats import spearmanr

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.calibrate import error_correlation  # noqa: E402
from ingest import store  # noqa: E402

MIN_LINES, N_BOOT = 100, 2000
ANY_NOTE = "wrong note"


def ci(stat, idx, rnd):
    vals = sorted(stat([idx[rnd.randrange(len(idx))] for _ in idx]) for _ in range(N_BOOT))
    return [vals[int(0.025 * N_BOOT)], vals[int(0.975 * N_BOOT) - 1]]


def main(cal_set, dirs):
    scores = {d.name: {r["page_id"]: r for r in map(json.loads, (d / "scores.jsonl").read_text().splitlines())} for d in dirs}
    out = {"cal_set": cal_set, "min_lines": MIN_LINES, "n_boot": N_BOOT,
           "teachers": {t: {"lines": len(s), "no_output": sum(r["no_output"] for r in s.values()),
                            "ned": sum(r["ed"] for r in s.values()) / sum(r["numsyms"] for r in s.values())}
                        for t, s in scores.items()}, "pairs": []}
    for a, b in itertools.combinations(scores, 2):
        lines = sorted(p for p in scores[a] if p in scores[b] and not scores[a][p]["no_output"] and not scores[b][p]["no_output"])
        A, B = [scores[a][p] for p in lines], [scores[b][p] for p in lines]
        cats = sorted(c for c in {c for r in A + B for c in r["errors"]}
                      if sum(c in r["errors"] for r in A) >= MIN_LINES and sum(c in r["errors"] for r in B) >= MIN_LINES)
        rnd, idx = random.Random(0), list(range(len(lines)))
        pair = {"a": a, "b": b, "n_lines": len(lines), "phi": {}}
        for c in [ANY_NOTE] + [c for c in cats if c != ANY_NOTE]:
            ea, eb = [c in r["errors"] for r in A], [c in r["errors"] for r in B]
            phi = lambda ix: error_correlation([ea[i] for i in ix], [eb[i] for i in ix])  # noqa: E731
            pair["phi"][c] = {"phi": phi(idx), "ci95": ci(phi, idx, rnd), "lines_a": sum(ea), "lines_b": sum(eb)}
        na, nb = [r["ed"] / r["numsyms"] for r in A], [r["ed"] / r["numsyms"] for r in B]
        rho = lambda ix: spearmanr([na[i] for i in ix], [nb[i] for i in ix]).statistic  # noqa: E731
        pair["spearman_ned"] = {"rho": rho(idx), "ci95": ci(rho, idx, rnd)}
        out["pairs"].append(pair)
    md = [f"# Teacher error correlation on {cal_set}", "",
          "| teacher | lines | without output | NED |", "|---|---|---|---|"]
    md += [f"| {t} | {v['lines']} | {v['no_output']} | {v['ned']:.3f} |" for t, v in out["teachers"].items()]
    for p in out["pairs"]:
        md += ["", f"## {p['a']} vs {p['b']} ({p['n_lines']} lines with output from both)", "",
               f"Spearman of per-line NED: {p['spearman_ned']['rho']:.3f} (95% CI {p['spearman_ned']['ci95'][0]:.3f}-{p['spearman_ned']['ci95'][1]:.3f})", "",
               "| error category | lines with it (a / b) | phi (95% CI) |", "|---|---|---|"]
        md += [f"| {c} | {v['lines_a']} / {v['lines_b']} | {v['phi']:.3f} ({v['ci95'][0]:.3f}-{v['ci95'][1]:.3f}) |" for c, v in p["phi"].items()]
    base = store.ROOT / "reports" / f"teacher_correlation_{cal_set}"
    for ext, text in ((".json", json.dumps(out, indent=1)), (".md", "\n".join(md) + "\n")):
        tmp = base.with_name(f".{base.name}{ext}.tmp")
        tmp.write_text(text)
        tmp.replace(base.with_suffix(ext))
    print("\n".join(md))


if __name__ == "__main__":
    main(sys.argv[1], [Path(d) for d in sys.argv[2:]])
