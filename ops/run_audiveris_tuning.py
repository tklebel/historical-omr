"""Run Audiveris 5.9.0 (eval/run_audiveris.py unchanged) on the OLiMPiC scanned tuning line images (#119).
usage: python ops/run_audiveris_tuning.py <launcher> <out_dir> <workers> [first n]   -> <out_dir>/<page_id>.musicxml, runs.jsonl"""
import json, sys
from pathlib import Path
sys.path.insert(0, ".")
from eval import run_audiveris, harness
launcher, out, workers = sys.argv[1], Path(sys.argv[2]), int(sys.argv[3])
n = int(sys.argv[4]) if len(sys.argv) > 4 else None
rows = harness.load_manifest("olimpic-scanned", "tuning")[:n]
run_audiveris.WORKERS = workers
sys.argv = ["run_audiveris.py", launcher, str(out)] + [r["image"] for r in rows]
run_audiveris.main()
