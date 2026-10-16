"""Calibrate firewall.keys.SYM_THRESHOLD on real OMR output (DECISIONS / STATE 2026-10-13).

Positive: a competitor transcription of an eval page vs that page's answer (same music, with OMR errors).
Negative: the same transcription vs every answer of a DIFFERENT eval set (different works by construction).
No harness call, so no sealed look is used. Output: data/firewall/sym_calibration.json.

usage: python ops/calibrate_sym.py [workers]
"""
import json
import sys
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall import eval_grams  # noqa: E402
from firewall.keys import MIN_GRAMS, SYM_N, SYM_THRESHOLD, containment  # noqa: E402

RUNS = ROOT / "data" / "runs"
SETS = {"musicorpus-test": "musicorpus-test", "openscore-lieder-camera": "openscore-lieder-camera",
        "openscore-quartets-camera": "openscore-quartets-camera", "polish-scores": "polish-scores"}
PRED_DIRS = {  # tool -> {eval set: prediction dir}
    "copista-28m": {s: RUNS / "copista-28m-1.3.4" / s for s in SETS},
    "copista-2m": {s: RUNS / "copista-2m-1.3.4" / s for s in SETS},
    "audiveris": {"musicorpus-test": RUNS / "audiveris-5.9.0/musicorpus-test",
                  "openscore-lieder-camera": RUNS / "audiveris-5.9.0/openscore-lieder-camera",
                  "openscore-quartets-camera": RUNS / "audiveris-5.9.0/openscore-quartets-camera",
                  "polish-scores": RUNS / "audiveris-5.9.0/polish-kern"},
}


def _grams(job):
    tool, s, page, path = job
    try:
        return tool, s, page, sorted(eval_grams.file_grams(path)), ""
    except Exception as e:   # an unparseable prediction is a model failure, counted, not a calibration point
        return tool, s, page, None, f"{type(e).__name__}"


def main(workers=16):
    answers = eval_grams.build(workers, kinds=("eval",))
    jobs = []
    for tool, dirs in PRED_DIRS.items():
        for s, d in dirs.items():
            for f in sorted(d.glob("p*.*")):
                if f.suffix in (".musicxml", ".krn") and f"{s}/{f.stem}" in answers:
                    jobs.append((tool, s, f.stem, f))
    with Pool(workers) as pool:
        preds = pool.map(_grams, jobs, chunksize=4)
    rows, unparsed = [], 0
    for tool, s, page, g, err in preds:
        if g is None:
            unparsed += 1
            continue
        g = {tuple(x) for x in g}
        own = answers[f"{s}/{page}"]
        neg = max((containment(g, a) for k, a in answers.items() if not k.startswith(s + "/")), default=0.0)
        rows.append({"tool": tool, "set": s, "page": page, "n_pred": len(g), "n_answer": len(own),
                     "pos": containment(g, own), "neg_max": neg,
                     "measurable": min(len(g), len(own)) >= MIN_GRAMS})
    m = [r for r in rows if r["measurable"]]
    sweep = {}
    for t in (0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5):
        sweep[t] = {"recall": round(sum(r["pos"] >= t for r in m) / len(m), 4),
                    "false_flag_rate": round(sum(r["neg_max"] >= t for r in m) / len(m), 4)}
    per_tool = {tool: {"n": sum(r["tool"] == tool for r in m),
                       "recall_at_current": round(sum(r["pos"] >= SYM_THRESHOLD for r in m if r["tool"] == tool)
                                                  / max(1, sum(r["tool"] == tool for r in m)), 4)} for tool in PRED_DIRS}
    out = {"n_predictions": len(preds), "unparsed": unparsed, "n_measurable": len(m),
           "n_too_short": len(rows) - len(m), "SYM_N": SYM_N, "MIN_GRAMS": MIN_GRAMS,
           "current_threshold": SYM_THRESHOLD, "max_neg": max(r["neg_max"] for r in m),
           "sweep": sweep, "per_tool": per_tool, "rows": rows}
    (ROOT / "data" / "firewall" / "sym_calibration.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main(int(sys.argv[1]) if len(sys.argv) > 1 else 16)
