"""Ledger check: exit 0 only when at least MIN result files matching GLOB are tuning-dev scores (1,396 lines, tier tuning)
under the CURRENT harness hash. Reads the numbers, not the names. usage: python ops/check_result.py 'data/eval/results/x*/olimpic-scanned.tuning*.json' MIN"""
import glob
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from eval.harness import harness_hash  # noqa: E402

pat, need = sys.argv[1], int(sys.argv[2])
ok = [f for f in glob.glob(pat) if (lambda r: r.get("n_pages") == 1396 and r.get("tier") == "tuning" and r.get("harness_hash") == harness_hash()
                                    and isinstance(r.get("omr_ned"), float))(json.load(open(f)))]
print(f"{len(ok)} valid of {need} needed")
sys.exit(0 if len(ok) >= need else 1)
