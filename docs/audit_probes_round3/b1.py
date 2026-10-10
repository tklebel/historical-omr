import os, sys, tempfile, time
d = tempfile.mkdtemp(); os.environ["OMR_DATA"] = d
sys.path.insert(0, sys.argv[1])
import ops.heartbeat as hb
clock = [1_000_000.0]
hb.time.time = lambda: clock[0]
h = hb.Heartbeat("s", worker="w")
for i in range(100):           # progress for 100 beats, 5 s apart
    h.beat(i); clock[0] += 5
for i in range(3 * 3600 // 5):  # stuck for 3 h, still beating
    h.beat(99); clock[0] += 5
r = hb.report(3600, 3600, now=clock[0])
print(r)
print("escalations 2h:", hb.escalations(r, 2))
# window bug: fast beats, window longer than KEEP*interval
h2 = hb.Heartbeat("s2", worker="w")
for i in range(2000):   # 1 item per 5 s beat, ~2.8 h
    h2.beat(i); clock[0] += 5
r2 = [x for x in hb.report(3600, 3600, now=clock[0]) if x["stage"] == "s2"][0]
print("true items in last 3600 s = 720; reported done_in_window =", r2["done_in_window"], "total", r2["total"])
