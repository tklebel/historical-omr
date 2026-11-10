"""PLAN_v2 Part G win rule, 3 seeds vs 3 seeds on one eval set, same harness_hash. Lower OMR-NED is better; candidate wins only when
gap >= 0.02, the song-level paired CI of (candidate - incumbent) lies below 0, predicted/GT symbol ratio in [0.97, 1.03], and
failed conversions and hit_max_len are each <= incumbent + 5 (summed over seeds). Scores come from the harness; this file only decides.
usage: python eval/partg_verdict.py <cand_dir>... -- <inc_dir>...   (dirs with olimpic-scanned.tuning[.sN].json and score.stdout)"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.harness import paired_bootstrap  # noqa: E402

GAP, RATIO, SLACK = 0.02, (0.97, 1.03), 5


def pooled(rs: list) -> dict:
    """Per page, mean over the seeds' ed and numsyms; the pooled result the harness bootstrap can pair."""
    if len(rs) != 3:
        raise ValueError(f"Part G compares 3 seeds against 3 seeds, got {len(rs)}")
    keys = {r["harness_hash"] for r in rs}
    if len(keys) != 1:
        raise ValueError("seeds scored under different harness hashes")
    by = [{p["page_id"]: p for p in r["pages"]} for r in rs]
    pages = [{**by[0][i], "ed": sum(b[i]["ed"] for b in by) / 3, "numsyms": sum(b[i]["numsyms"] for b in by) / 3,
              "gt_numsyms": sum(b[i]["gt_numsyms"] for b in by) / 3} for i in sorted(by[0])]
    return {**rs[0], "pages": pages, "omr_ned": sum(r["omr_ned"] for r in rs) / 3}


def verdict(cand: list, inc: list) -> dict:
    a, b = pooled(cand), pooled(inc)
    pb = paired_bootstrap(a, b)
    ratio = sum(p["numsyms"] - p["gt_numsyms"] for p in a["pages"]) / sum(p["gt_numsyms"] for p in a["pages"])   # harness numsyms = symbols in both scores
    fail = lambda rs: sum(r.get("n_failed_lines", 0) + r.get("n_replaced_by_placeholder", 0) for r in rs)  # noqa: E731
    maxlen = lambda rs: sum(r["hit_max_len"] for r in rs)  # noqa: E731
    bad = []
    if -pb["delta"] < GAP:
        bad.append("gap")
    if not pb["ci95"][1] < 0:
        bad.append("ci")
    if not RATIO[0] <= ratio <= RATIO[1]:
        bad.append("symbol_ratio")
    if fail(cand) > fail(inc) + SLACK:
        bad.append("failed_conversion")
    if maxlen(cand) > maxlen(inc) + SLACK:
        bad.append("hit_max_len")
    return {"win": not bad, "failed_clauses": bad, "gap": -pb["delta"], "ci95_delta": pb["ci95"], "symbol_ratio": ratio,
            "failed": [fail(cand), fail(inc)], "hit_max_len": [maxlen(cand), maxlen(inc)]}


def load(d: str) -> list:
    out = []
    for f, sfx in (("olimpic-scanned.tuning.json", ""), ("olimpic-scanned.tuning.s1.json", ""), ("olimpic-scanned.tuning.s2.json", "")):
        r = json.loads((Path(d) / f).read_text())
        out.append(r)
    return out


if __name__ == "__main__":
    i = sys.argv.index("--")
    c, n = [load(d) for d in sys.argv[1:i]], [load(d) for d in sys.argv[i + 1:]]
    print(json.dumps(verdict(sum(c, []), sum(n, [])), indent=1))
