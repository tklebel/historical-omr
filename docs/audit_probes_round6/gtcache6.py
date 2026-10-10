"""Audit 6: GT facts cache - 16 threads on 4 files, 2 processes; nothing written next to the GT; version change re-parses."""
import os, sys, tempfile, threading, json, hashlib, multiprocessing as mp
d = tempfile.mkdtemp(); os.environ["OMR_DATA"] = d + "/data"
sys.path.insert(0, "/data/nfs/ruggsea/historical-omr")
from pathlib import Path
import eval.harness as h
gtdir = Path(d) / "gt"; gtdir.mkdir()
X = '<?xml version="1.0"?><score-partwise version="4.0"><part-list><score-part id="P1"><part-name>x</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes><divisions>1</divisions><time><beats>4</beats><beat-type>4</beat-type></time><clef><sign>G</sign><line>2</line></clef></attributes>{}</measure></part></score-partwise>'
N = lambda s, o: f'<note><pitch><step>{s}</step><octave>{o}</octave></pitch><duration>1</duration><type>quarter</type></note>'
files = []
for i, s in enumerate("CDEF"):
    p = gtdir / f"g{i}.musicxml"; p.write_text(X.format(N(s, 4) * 4)); files.append(p)
before = sorted(os.listdir(gtdir))
errs, out = [], []
def w(p):
    try: out.append((p.name, h._gt_facts(p)["key"][:8]))
    except Exception as e: errs.append(repr(e))
ts = [threading.Thread(target=w, args=(files[i % 4],)) for i in range(16)]
[t.start() for t in ts]; [t.join() for t in ts]
cache = sorted(os.listdir(Path(d) / "data/cache/gt_facts"))
print("thread errors:", errs, "| distinct keys per file:", {n: len({k for m, k in out if m == n}) for n in {m for m, _ in out}})
print("cache files:", len(cache), "tmp leftovers:", [c for c in cache if c.endswith(".tmp")], "| GT folder unchanged:", before == sorted(os.listdir(gtdir)))
def pw(i): h._gt_facts(files[0])
ps = [mp.Process(target=pw, args=(i,)) for i in range(4)]; [p.start() for p in ps]; [p.join() for p in ps]
print("process exit codes:", [p.exitcode for p in ps])
# a cached fact must not survive a change of the facts code: fake a version change, plant a wrong cached fact
real = h._facts_version()
k = Path(d) / "data/cache/gt_facts" / f"{hashlib.sha256(files[1].read_bytes()).hexdigest()}-{real}.json"
k.write_text(json.dumps({"key": "planted", "notes": 0}))
print("planted fact at current version is trusted (expected, cache is not re-verified):", h._gt_facts(files[1]))
h._facts_version = lambda: "otherversion"
print("after version change re-parsed:", h._gt_facts(files[1])["key"][:8] != "planted")
