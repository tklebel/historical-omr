"""PLAN_v2 Part G win rule, 3 seeds vs 3 seeds on one eval set, same harness_hash. Lower OMR-NED is better. The candidate wins only when
gap >= GAP (GAP_MANY after more than 30 candidates), gap >= expected best-of-k selection gain (incumbent seed sd * sqrt(2 ln k)), the song-level paired
CI of (candidate - incumbent) lies below 0, predicted/GT symbol ratio in [0.97, 1.03], failed conversions and hit_max_len each <= incumbent + 5 (summed over
seeds), same hardware class. Scores come from the harness; this file only decides.
usage: python eval/partg_verdict.py SPEC.json [--expect EXPECTED.json]
SPEC: {"k_tested": int, "candidate": {"hardware": str, "seeds": [{"result": path, "stdout": path}] x3}, "incumbent": {...}}; stdout = the score.stdout of the seed
(its last line is the JSON of train/predict_smt.py score, which carries hit_max_len and n_failed_lines the harness result file lacks).
--expect compares the verdict with a committed one (win, clauses, numbers to 1e-9) and exits 1 on any difference."""
import json
import math
import statistics
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.harness import paired_bootstrap  # noqa: E402

GAP, GAP_MANY, MANY, RATIO, SLACK = 0.02, 0.03, 30, (0.97, 1.03), 5


def pooled(rs: list) -> dict:
    """Per page, mean over the seeds' ed and numsyms; the pooled result the harness bootstrap can pair."""
    if len(rs) != 3:
        raise ValueError(f"Part G compares 3 seeds against 3 seeds, got {len(rs)}")
    if len({r["harness_hash"] for r in rs}) != 1:
        raise ValueError("seeds scored under different harness hashes")
    by = [{p["page_id"]: p for p in r["pages"]} for r in rs]
    if any(b.keys() != by[0].keys() for b in by):
        raise ValueError("seeds do not cover the same line ids")
    pages = [{**by[0][i], "ed": sum(b[i]["ed"] for b in by) / 3, "numsyms": sum(b[i]["numsyms"] for b in by) / 3,
              "gt_numsyms": sum(b[i]["gt_numsyms"] for b in by) / 3} for i in sorted(by[0])]
    return {**rs[0], "pages": pages, "omr_ned": sum(r["omr_ned"] for r in rs) / 3}


def verdict(cand: list, inc: list, k_tested: int = 1, hardware: tuple = ("same", "same")) -> dict:
    """cand/inc: 3 result dicts each, with hit_max_len and n_failed_lines (missing = KeyError, never defaulted)."""
    if hardware[0] != hardware[1]:
        raise ValueError(f"different hardware class: {hardware}")
    a, b = pooled(cand), pooled(inc)
    pb = paired_bootstrap(a, b)    # refuses a different harness hash, eval set, tier, ground truth
    gap = round(-pb["delta"], 10)
    need = GAP_MANY if k_tested > MANY else GAP
    sel = statistics.stdev([r["omr_ned"] for r in inc]) * math.sqrt(2 * math.log(k_tested)) if k_tested > 1 else 0.0
    ratio = sum(p["numsyms"] - p["gt_numsyms"] for p in a["pages"]) / sum(p["gt_numsyms"] for p in a["pages"])   # harness numsyms = symbols in both scores
    fail = lambda rs: sum(r["n_failed_lines"] + r["n_replaced_by_placeholder"] for r in rs)  # noqa: E731
    maxlen = lambda rs: sum(r["hit_max_len"] for r in rs)  # noqa: E731
    bad = []
    if gap < need:
        bad.append("gap")
    if gap < sel:
        bad.append("best_of_k")
    if not pb["ci95"][1] < 0:
        bad.append("ci")
    if not RATIO[0] <= ratio <= RATIO[1]:
        bad.append("symbol_ratio")
    if fail(cand) > fail(inc) + SLACK:
        bad.append("failed_conversion")
    if maxlen(cand) > maxlen(inc) + SLACK:
        bad.append("hit_max_len")
    return {"win": not bad, "failed_clauses": bad, "gap": gap, "needed_gap": need, "selection_gain": sel, "k_tested": k_tested,
            "ci95_delta": pb["ci95"], "symbol_ratio": ratio, "failed": [fail(cand), fail(inc)], "hit_max_len": [maxlen(cand), maxlen(inc)]}


def load_side(side: dict) -> list:
    out = []
    for s in side["seeds"]:
        r = json.loads(Path(s["result"]).read_text())
        extra = json.loads(Path(s["stdout"]).read_text().strip().splitlines()[-1])
        if extra["model"] != r["model"] or extra["omr_ned"] != r["omr_ned"]:
            raise ValueError(f"{s['stdout']} is not the score of {s['result']}")
        out.append({**r, "hit_max_len": extra["hit_max_len"], "n_failed_lines": extra["n_failed_lines"]})
    return out


def from_spec(spec: dict) -> dict:
    return verdict(load_side(spec["candidate"]), load_side(spec["incumbent"]), spec.get("k_tested", 1),
                   (spec["candidate"]["hardware"], spec["incumbent"]["hardware"]))


if __name__ == "__main__":
    v = from_spec(json.loads(Path(sys.argv[1]).read_text()))
    print(json.dumps(v, indent=1))
    if "--expect" in sys.argv:
        exp = json.loads(Path(sys.argv[sys.argv.index("--expect") + 1]).read_text())
        same = all(v[k] == exp[k] for k in ("win", "failed_clauses", "failed", "hit_max_len", "k_tested")) and all(
            abs(v[k] - exp[k]) < 1e-9 for k in ("gap", "symbol_ratio", "needed_gap", "selection_gain")) and all(
            abs(x - y) < 1e-9 for x, y in zip(v["ci95_delta"], exp["ci95_delta"]))
        sys.exit(0 if same else 1)
