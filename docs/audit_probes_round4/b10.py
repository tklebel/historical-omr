import os, sys, time, threading, tempfile, subprocess, json
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
T = sys.argv[1]
d = tempfile.mkdtemp(); os.environ["OMR_DATA"] = d
HITS = []
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append((time.time(), self.path))
        body = b"User-agent: *\nAllow: /\n" if self.path == "/robots.txt" else b"ok"
        self.send_response(200); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
host = f"127.0.0.1:{srv.server_port}"
open(f"{d}/allow.txt", "w").write(host + "\n"); os.environ["OMR_ALLOWLIST"] = f"{d}/allow.txt"
sys.path.insert(0, T)
import ingest.polite as p
child = f'''
import sys; sys.path.insert(0, {T!r}); import ingest.polite as p, threading
c = p.Polite(min_interval_s=1.0)
ts = [threading.Thread(target=lambda i=i: c.get("http://{host}/c%d" % i)) for i in range(3)]
[t.start() for t in ts]; [t.join() for t in ts]
'''
procs = [subprocess.Popen([sys.executable, "-c", child], env=os.environ) for _ in range(2)]
insts = [p.Polite(min_interval_s=1.0) for _ in range(2)]
ths = [threading.Thread(target=lambda c=c, i=i: c.get(f"http://{host}/t{i}")) for c in insts for i in range(3)]
[t.start() for t in ths]; [t.join() for t in ths]; [q.wait() for q in procs]
ts = sorted(t for t, _ in HITS)
gaps = [round(b - a, 3) for a, b in zip(ts, ts[1:])]
print(f"requests {len(ts)} (incl robots {sum(1 for _, x in HITS if x=='/robots.txt')}), min gap {min(gaps)} s, gaps {gaps}")
