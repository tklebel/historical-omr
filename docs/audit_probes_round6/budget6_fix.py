"""Audit 6: B21 retest + the check-then-write window in measured_usage (changed_at read, then cache written)."""
import os, sys, json, tempfile, threading, time, subprocess
root = tempfile.mkdtemp(); os.environ.update(OMR_DATA=root+"/data", OMR_BUDGET_BYTES=str(10**9), OMR_NOTIFY="/bin/true", OMR_FS_MIN_FREE="0")
os.makedirs(root+"/data", exist_ok=True)
sys.path.insert(0, "/tmp/claude-1004/-data-nfs-ruggsea-historical-omr/9f164670-b1a7-40ab-8562-fd9fd5721887/scratchpad/a6/fix"); from ingest import budget as b
from pathlib import Path
R = Path(root)
orig = b._changed_at
gate = threading.Event(); go = threading.Event()
def slow_changed_at():
    v = orig()
    if threading.current_thread().name == "measurer":
        gate.set(); go.wait(5)   # the measurer is descheduled right after reading changed_at (no lock held)
    return v
b._changed_at = slow_changed_at
rid = b.reserve("downloader", 500*10**6, root=R)
t = threading.Thread(target=lambda: b.measured_usage(R, force=True), name="measurer"); t.start()
gate.wait(5)
subprocess.run(["truncate", "-s", str(500*10**6), str(R/"data"/"big.bin")])   # downloader writes 500 MB
b.release(rid)                                                                 # releases: cache dropped, changed_at stamped
go.set(); t.join()
c = json.loads((R/"data/budget/usage.json").read_text())
true = int(subprocess.run(["/usr/bin/du","-sb",str(R)],capture_output=True,text=True).stdout.split()[0])
print(f"cached used {c['bytes']/1e6:.0f} MB, true used {true/1e6:.0f} MB")
b._changed_at = orig
try:
    b.reserve("next", 450*10**6, root=R); print(f"next reserve 450 MB GRANTED -> real total {(true+450e6)/1e6:.0f} MB vs pause line 800 MB")
except b.BudgetRefused as e: print("next reserve refused:", e)
