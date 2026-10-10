import os, sys, json, tempfile, threading, multiprocessing as mp, time, subprocess
root = tempfile.mkdtemp(); os.environ.update(OMR_DATA=root+"/data", OMR_BUDGET_BYTES=str(10**9), OMR_NOTIFY="/bin/true", OMR_FS_MIN_FREE="0")
os.makedirs(root+"/data", exist_ok=True)
sys.path.insert(0, "/data/nfs/ruggsea/historical-omr"); from ingest import budget as b
from pathlib import Path
R = Path(root)
def one(i, out):
    try: out.append(b.reserve(f"w{i}", 150*10**6, root=R))
    except b.BudgetRefused as e: out.append("refused")
    except Exception as e: out.append(f"CRASH {type(e).__name__}")
def reset():
    for f in ("reservations.json", "PAUSED", "usage.json"): (R/"data"/"budget"/f).unlink(missing_ok=True)
print("threads, 8 x 150 MB on 1 GB (pause line 800 MB):")
for run in range(5):
    reset(); out=[]; ts=[threading.Thread(target=one, args=(i,out)) for i in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]
    ids=[o for o in out if len(o)==12]; held=json.loads((R/"data/budget/reservations.json").read_text())
    print(f" run {run}: granted {len(ids)}, in file {len(held)}, all granted in file {set(ids)<=set(held)}, other {[o for o in out if len(o)!=12][:3]}")
def proc(i, q):
    try: q.put(b.reserve(f"p{i}", 150*10**6, root=R))
    except b.BudgetRefused: q.put("refused")
    except Exception as e: q.put(f"CRASH {type(e).__name__}")
print("processes, 8 x 150 MB:")
for run in range(5):
    reset(); q=mp.Queue(); ps=[mp.Process(target=proc, args=(i,q)) for i in range(8)]
    [p.start() for p in ps]; [p.join() for p in ps]; out=[q.get() for _ in ps]
    ids=[o for o in out if len(o)==12]; held=json.loads((R/"data/budget/reservations.json").read_text())
    print(f" run {run}: granted {len(ids)}, in file {len(held)}, all granted in file {set(ids)<=set(held)}, other {sorted(set(o for o in out if len(o)!=12))}")
# stale-du race: a du that starts before a release and ends after it caches the pre-download usage
print("stale du across a release:")
reset()
fake = Path(tempfile.mkdtemp()); (fake/"du").write_text("#!/bin/bash\nsleep 2\nexec /usr/bin/du \"$@\"\n"); (fake/"du").chmod(0o755)
os.environ["PATH"] = f"{fake}:{os.environ['PATH']}"
rid = b.reserve("downloader", 500*10**6, root=R)          # downloader reserves 500 MB
t = threading.Thread(target=lambda: b.measured_usage(R, force=True)); t.start()   # someone's du starts (slow tree)
time.sleep(0.5)
subprocess.run(["truncate", "-s", str(500*10**6), str(R/"data"/"big.bin")])         # downloader writes 500 MB (apparent size)
b.release(rid)                                                                       # ... and releases; usage.json dropped
t.join()                                                                             # du finishes, writes a cache from before the write
c = json.loads((R/"data/budget/usage.json").read_text())
true = int(subprocess.run(["/usr/bin/du","-sb",str(R)],capture_output=True,text=True).stdout.split()[0])
print(f" cached used {c['bytes']/1e6:.0f} MB, true used {true/1e6:.0f} MB")
try:
    r2 = b.reserve("next", 450*10**6, root=R); print(f" next reserve 450 MB GRANTED -> real total {(true+450e6)/1e6:.0f} MB vs pause line 800 MB")
except b.BudgetRefused as e: print(" next reserve refused:", e)
