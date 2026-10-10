import os, sys, tempfile, threading, time
os.environ["OMR_DATA"] = tempfile.mkdtemp()
sys.path.insert(0, sys.argv[1])
import ingest.polite as po
p = po.Polite(min_interval_s=1.0); ts = []
def go(): p._wait_turn("h.example"); ts.append(time.time())
th = [threading.Thread(target=go) for _ in range(4)]; [t.start() for t in th]; [t.join() for t in th]
ts.sort(); print("threads, gaps between requests to one host (s):", [round(b-a, 3) for a, b in zip(ts, ts[1:])])
from firewall import keys as k
a = {"composer": "Beethoven", "title": "Piano Sonata Op. 13 Pathetique"}
b = {"composer": "Beethoven", "title": "Sonate pathetique"}
print("work keys A", k.work_keys(a), "B", k.work_keys(b))
items = {"t": {"split": "test", "meta": a}, "x": {"split": "train", "meta": b},
         "dev": {"split": "dev", "meta": {"composer": "Bach", "title": "BWV 66.6"}},
         "tr2": {"split": "train", "meta": {"composer": "Bach", "title": "Chorale BWV 66"}}}
links = k.find_links(items, 60, 0.3)
print("links", links)
train, removed, per = k.clean_split(items, links)
print("train kept", sorted(train), "removed", sorted(removed))
