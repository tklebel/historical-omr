"""M3 (checker part): generate data/reports/m3_checkers.md from the measured checker files, one table per calibration
set, one row per rule version. Numbers are copied from the JSON, never typed.

usage: python ops/report_calibration.py
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.calibrate import ERROR_TYPES  # noqa: E402
from ingest import store  # noqa: E402

CAL = store.ROOT / "calibration"
VERSIONS = [("v1", "every bar of every voice must fill the time signature, except the part's first and last bar"),
            ("v2", "v1, plus: first and last bar of each excerpt exempt (bar numbers restart); OLiMPiC lines carry their song's time signature"),
            ("v3", "v2, plus: a second voice may cover part of the bar; the fullest voice must fill it exactly")]
OUT = store.ROOT / "reports" / "m3_checkers.md"


def span(xs):
    lo, hi = min(xs), max(xs)
    return f"{lo:.3f}" if lo == hi else f"{lo:.3f}-{hi:.3f}"


def main():
    runs = {v: json.loads(next(CAL.glob(f"checkers.{v}-*.json")).read_text()) for v, _ in VERSIONS}
    first = runs["v1"]
    lines = ["# M3 calibration report: automatic checkers", "",
             f"Errors planted per type per seed: {first['per_type']}; seeds {first['seeds']}. A checker may filter an error "
             f"type only if the upper 95% bound of its false-accept rate is <= {first['far_bound']} AND the upper 95% bound "
             "of its false-reject rate on correct answers is <= 0.2 (both written before the first measurement).", "",
             "Rule versions of `measure_durations_ok` (bar lengths add up to the time signature):", ""]
    lines += [f"- {v}: {rule}" for v, rule in VERSIONS]
    for name in first["sets"]:
        lines += ["", f"## {name}", "",
                  "| version | answers | wrongly rejected correct answers (95% CI) | " + " | ".join(ERROR_TYPES) + " | types used |",
                  "|---|---|---|" + "---|" * len(ERROR_TYPES) + "---|"]
        for v, _ in VERSIONS:
            s = runs[v]["sets"][name]
            seeds = s["checkers"]["measure_durations_ok"]
            clean = seeds[0]["measured"]["_clean"]
            far = [span([r["measured"][t]["far"] for r in seeds]) for t in ERROR_TYPES]
            used = sorted({t for r in seeds for t, (d, _) in r["policy"].items() if d == "use"})
            lines.append(f"| {v} | {s['n_answers']} | {clean['frr']:.3f} ({clean['frr_ci'][0]:.3f}-{clean['frr_ci'][1]:.3f}) | "
                         + " | ".join(far) + f" | {', '.join(used) or 'none'} |")
    lines += ["", "Error-type columns: share of planted errors the checker accepted (false-accept rate), range over seeds.", ""]
    OUT.parent.mkdir(parents=True, exist_ok=True)
    tmp = OUT.with_name(f".{OUT.name}.tmp")
    tmp.write_text("\n".join(lines))
    tmp.replace(OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
