import os, sys, tempfile, io, json
d = tempfile.mkdtemp(); os.environ["OMR_DATA"] = d
sys.path.insert(0, sys.argv[1])
from PIL import Image
import ingest.store as st, ingest.canary as cn
def png(k):
    b = io.BytesIO(); Image.new("L", (40, 40), color=k % 256).save(b, "PNG"); return b.getvalue()
items = {f"i{k}": {"source": "S"} for k in range(300)}
led = st.Ledger("fetch", worker="w0")
def fn(item, meta):
    k = int(item[1:])
    if k % 50 == 0: raise st.Rejected("bad")
    return st.put(png(k), {"source": "S"})
print("reconcile", st.run_stage(led, items, fn))
m = cn.measure_from_ledger(led, items)
print("measured", m)
# B3: ordering across workers
l1 = st.Ledger("ord", worker="w1"); l0 = st.Ledger("ord", worker="w0")
import time
l1.record("x", "failed", "boom"); time.sleep(1.1); l0.record("x", "done")
print("B3 latest x:", l0.latest()["x"]["status"])
# same-second order across workers
l1.record("y", "failed", "boom"); l0.record("y", "done")
print("B3 same-second latest y:", l0.latest()["y"]["status"])
