"""T203 STRATA. Four damage measures per OLiMPiC scanned TUNING line (tier=='tuning' only). Logic copied from the helper's scan_proxies.py
(/home/ruggsea/.claude/jobs/a4bc27fe/tmp/omr_old/scan_proxies.py): speckle, skew, staff gap, gray-level histogram.
usage: strata_damage.py N_LINES_OR_all OUT.tsv   (taskset and OMP_NUM_THREADS set by the caller)"""
import json, sys, os, importlib.util
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import strata_proxies_helper as sp   # verbatim copy of the helper script
from multiprocessing import Pool
if __name__ == "__main__":
    n = sys.argv[1]; out = sys.argv[2]
    rows = sp.rows if n == "all" else sp.rows[::len(sp.rows)//int(n)][:int(n)]
    with Pool(8) as p: res = p.map(sp.one, rows, chunksize=4)
    k = list(res[0]); tmp = out + ".tmp"
    open(tmp, "w").write("\t".join(k) + "\n" + "\n".join("\t".join(str(x[c]) for c in k) for x in res) + "\n")
    os.replace(tmp, out); print("done", len(res))
