"""Phase 3a: measure each automatic checker on the REAL calibration sets (data/calibration/<set>/), per error type.

For every calibration set separately (printed piano systems and handwritten pages behave differently): parse the
human answers, plant PER_TYPE errors of each type with eval.calibrate.corrupt for each seed, and report the
checker's false-accept rate per type and false-reject rate on the clean answers, with Wilson 95% intervals, plus the
filter decision at FAR_BOUND. No model output and no harness call is involved.
Output: data/calibration/checkers.json (atomic). Answers music21 cannot parse are counted and skipped.

usage: python ops/calibrate_checkers.py [per_type] [n_seeds]
"""
import json
import os
import sys
from pathlib import Path

import music21 as m21

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.calibrate import filter_policy, measure_checker, measure_durations_ok  # noqa: E402
from ingest import store  # noqa: E402

CHECKERS = {"measure_durations_ok": measure_durations_ok}
FAR_BOUND = 0.10   # written 2026-10-16 before the first real measurement: a checker may filter an error type only
                   # if it lets through at most 1 in 10 labels carrying it (upper 95% bound)
OUT = store.ROOT / "calibration" / "checkers.json"


def load_set(d: Path) -> tuple[list, int]:
    scores, failed = [], 0
    for line in (d / "manifest.jsonl").read_text().splitlines():
        try:
            scores.append(m21.converter.parse(json.loads(line)["gt"]))
        except Exception as e:  # noqa: BLE001  music21 raises many types on bad MusicXML; counted, not hidden
            print("unparsable", line[:80], type(e).__name__, flush=True)
            failed += 1
    return scores, failed


def main(per_type: int = 200, n_seeds: int = 3):
    out = {"far_bound": FAR_BOUND, "per_type": per_type, "seeds": list(range(n_seeds)), "sets": {}}
    for d in sorted(p for p in (store.ROOT / "calibration").iterdir() if (p / "manifest.jsonl").exists()):
        scores, failed = load_set(d)
        print(d.name, len(scores), "answers parsed,", failed, "unparsable", flush=True)
        per_set = {"n_answers": len(scores), "n_unparsable": failed, "checkers": {}}
        for name, checker in CHECKERS.items():
            runs = []
            for seed in range(n_seeds):
                m = measure_checker(checker, scores, per_type=per_type, seed=seed)
                for v in m.values():
                    v.pop("planted", None)
                runs.append({"seed": seed, "measured": m, "policy": filter_policy(m, FAR_BOUND)})
                print(d.name, name, "seed", seed, {k: v.get("far", v.get("frr")) for k, v in m.items()}, flush=True)
            per_set["checkers"][name] = runs
        out["sets"][d.name] = per_set
    tmp = OUT.with_name(f".{OUT.name}.tmp")
    tmp.write_text(json.dumps(out, indent=1))
    os.replace(tmp, OUT)
    print("wrote", OUT)


if __name__ == "__main__":
    main(*(int(a) for a in sys.argv[1:]))
