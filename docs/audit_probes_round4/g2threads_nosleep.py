import os, sys, tempfile, threading, time, json
T = sys.argv[1]; d = tempfile.mkdtemp(); root = tempfile.mkdtemp()
os.environ.update(OMR_DATA=d, OMR_BUDGET_BYTES=str(10**9), OMR_FS_MIN_FREE="0", OMR_NOTIFY="/bin/true")
sys.path.insert(0, T)
import ingest.budget as b
real_load = b._load
def slow_load():  # widen the read-modify-write window a little, as a slow NFS read would
    r = real_load(); time.sleep(0.05); return r
#b._load = slow_load
b.measured_usage(root=__import__("pathlib").Path(root), force=True)
granted = []
def go(i):
    try:
        granted.append(b.reserve(f"t{i}", 150 * 10**6, root=__import__("pathlib").Path(root)))
    except b.BudgetRefused as e:
        pass
ts = [threading.Thread(target=go, args=(i,)) for i in range(8)]
[t.start() for t in ts]; [t.join() for t in ts]
res = json.loads(open(f"{d}/budget/reservations.json").read())
print(f"threads 8 x 150 MB on a 1 GB budget (pause line 800 MB): reserve() returned {len(granted)} ids; reservations.json holds {len(res)} = {sum(v['bytes'] for v in res.values())/1e6:.0f} MB")
