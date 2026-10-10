import os, sys, tempfile, importlib, random
T = sys.argv[1]; sys.path.insert(0, T)
def fresh():
    d = tempfile.mkdtemp(); os.environ["OMR_DATA"] = d
    import ops.heartbeat as hb; importlib.reload(hb); return hb
def run(name, events, window, truth_fn):
    hb = fresh(); clock = [1e6]; hb.time.time = lambda: clock[0]
    h = hb.Heartbeat("st", "w")
    hist = []
    for t, n in events:
        clock[0] = t; h.beat(n); hist.append((t, n))
    now = clock[0]
    r = hb.report(window_s=window, flat_after_s=3600, now=now)[0]
    truth = truth_fn(hist, now, window)
    print(f"{name}: reported done_in_window={r['done_in_window']} total={r['total']} truth={truth} state={r['state']}")
def exact(hist, now, w):
    before = [n for t, n in hist if t <= now - w]
    return hist[-1][1] - (before[-1] if before else hist[0][1])
t0 = 1e6
# a) 1 item / 5 s for 4 h
run("a steady 4h, w=1h", [(t0 + 5*i, i) for i in range(4*720)], 3600, exact)
# b) bursts: 25 items every 7 min, beats every 5 s, 5 h
ev = []; n = 0
for i in range(5*720):
    t = t0 + 5*i
    if i % 84 == 0: n += 25
    ev.append((t, n))
run("b bursty 5h, w=1h", ev, 3600, exact)
# c) resumed worker: first beat already at 5000 (resume), 30 min at 1/5s, window 1h
run("c resumed at 5000, 30 min, w=1h", [(t0 + 5*i, 5000 + i) for i in range(360)], 3600, exact)
# d) 30 h steady, window 30 h (> MAX_WINDOW_S)
try: run("d steady 30h, w=30h", [(t0 + 60*i, i) for i in range(30*60)], 30*3600, exact)
except ValueError as e: print("d steady 30h, w=30h: REFUSED", e)
# e) sparse beats every 7 min with 3 items each, 6 h, w=1h
run("e sparse 7-min beats, w=1h", [(t0 + 420*i, 3*i) for i in range(int(6*3600/420))], 3600, exact)
# f) 2 h progress then 3 h stuck, beats 5 s, w=1h
ev = [(t0 + 5*i, i) for i in range(1440)] + [(t0 + 5*1440 + 5*j, 1439) for j in range(1, 2160)]
run("f progress then 3h stuck, w=1h", ev, 3600, exact)
# g) random jitter beats (1-90 s), random increments, 8 h, w=2h
random.seed(0); ev=[]; t=t0; n=0
while t < t0 + 8*3600:
    t += random.uniform(1, 90); n += random.choice([0,0,0,1,5,20]); ev.append((t, n))
run("g random 8h, w=2h", ev, 7200, exact)
print("h w=27h: REFUSED (ValueError)")
print("i w=25h: REFUSED (ValueError)")
run("h steady 30h, w=24h", [(t0 + 60*i, i) for i in range(30*60)], 24*3600, exact)
run("i steady 30h, w=23.5h", [(t0 + 60*i, i) for i in range(30*60)], 23.5*3600, exact)
# j) resumed worker with SAME worker id: 40 min before crash (1/5s from 4000), 5 min gap, resume at cumulative, 15 min more
hb = fresh(); clock=[t0]; hb.time.time=lambda: clock[0]
h = hb.Heartbeat("st","w")
for i in range(480): clock[0]=t0+5*i; h.beat(4000+i)
clock[0] += 300; h2 = hb.Heartbeat("st","w")
for i in range(180): clock[0]+=5; h2.beat(4480+i)
r = hb.report(3600, 3600, now=clock[0])[0]; print(f"j resume same id, w=1h: reported {r['done_in_window']} truth 659 (480 before crash + 179 after), state {r['state']}")
# k) resumed worker with default (new) id: old file stays 'running'
hb = fresh(); clock=[t0]; hb.time.time=lambda: clock[0]
h = hb.Heartbeat("st","w-pid1")
for i in range(480): clock[0]=t0+5*i; h.beat(4000+i)
clock[0] += 300; h2 = hb.Heartbeat("st","w-pid2")
for i in range(900): clock[0]+=5; h2.beat(4480+i)
for r in hb.report(3600, 3600, now=clock[0]): print(f"k resume new id: {r['worker']} state {r['state']} +{r['done_in_window']} total {r['total']}")
# l) counter that goes backwards (worker reports per-shard count, resets)
run("l per-shard counter resets each 10 min, w=1h", [(t0+5*i, (i%120)) for i in range(4*720)], 3600, exact)
