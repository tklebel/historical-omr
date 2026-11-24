"""Run eval/run_copista.py with 8 workers on the given images (module constant overridden here, file untouched). usage: python ops/copcrop_run.py <out dir> <images...>"""
import sys
sys.path.insert(0, ".")
from eval import run_copista
run_copista.WORKERS = 8
sys.argv = ["run_copista", "28m"] + sys.argv[1:]
run_copista.main()
