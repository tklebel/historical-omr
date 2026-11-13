"""End-to-end injection through ops/probe.py (the real fetcher, a subprocess per URL) against a local HTTP server (CRAWL_RESILIENCE_SPEC section 7).
1. 503 burst: the server answers 503 (Retry-After 1) to the first 2 page requests, then 200. Expect: probe ends 200, the host's rate is halved (state file), hits show the retries.
2. 403 wall: the server always answers 403 on pages. Expect: after 5 consecutive 403 the host is tripped, later probes are refused without touching the server (hit count stops).
Also shown failing once: with the server healthy the same assertions about halving/tripping must NOT hold (a healthy host is not halved or tripped).
usage: .venv/bin/python tests/e2e_polite_injection.py   (cleans up its data/polite/127.0.0.1_* state)"""
import json, os, subprocess, sys, threading, glob
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
R = Path(__file__).resolve().parent.parent
mode = {"kind": "ok", "n": 0}
hits = []

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == "/robots.txt":
            self.send_response(404); self.end_headers(); return
        hits.append(self.path); mode["n"] += 1
        code = 200
        if mode["kind"] == "503" and mode["n"] <= 2: code = 503
        if mode["kind"] == "403": code = 403
        self.send_response(code)
        if code == 503: self.send_header("Retry-After", "1")
        self.end_headers(); self.wfile.write(b"x" * 10)

srv = HTTPServer(("127.0.0.1", 0), H); port = srv.server_address[1]
threading.Thread(target=srv.serve_forever, daemon=True).start()
host = f"127.0.0.1:{port}"
def probe(path):
    p = subprocess.run([sys.executable, str(R / "ops/probe.py"), f"http://{host}{path}", "--max-bytes", "0"], capture_output=True, text=True, timeout=300, env=dict(os.environ, GRID_TASK="e2e-injection"))
    return json.loads(p.stdout.splitlines()[0])
def state():
    f = R / "data/polite" / f"{host.replace(':', '_')}.json"
    return json.load(open(f)) if f.exists() else {}
fails = []
def check(label, ok, detail):
    print(("PASS " if ok else "FAIL ") + label, detail); (None if ok else fails.append(label))

mode.update(kind="ok", n=0); hits.clear()
r = probe("/a"); s = state()
check("healthy host: 200, not halved, not tripped", r["status"] == 200 and not s.get("tripped") and s.get("rate", 1) >= 1, {"status": r["status"], "state": s})
mode.update(kind="503", n=0); hits.clear()
r = probe("/b"); s = state()
check("503 burst: probe ends 200 after retries, request count > 1, rate halved", r["status"] == 200 and len([h for h in hits if h == "/b"]) >= 3 and s.get("rate", 1) < 1, {"status": r["status"], "hits": len(hits), "rate": s.get("rate")})
for f in glob.glob(str(R / "data/polite" / f"{host.replace(':', '_')}*")): os.remove(f)
mode.update(kind="403", n=0); hits.clear()
for i in range(8):
    try: r = probe(f"/w{i}")
    except Exception as e: r = {"status": None, "err": repr(e)[:80]}
s = state(); n = len(hits)
check("403 wall: host tripped after 5 consecutive 403", bool(s.get("tripped")), {"consecutive": s.get("consecutive_blocks"), "tripped_at": s.get("tripped_at")})
r = probe("/after"); 
check("403 wall: later probe refused without touching the server", r.get("status") is None and len(hits) == n, {"answer": str(r)[:100], "hits_before": n, "hits_after": len(hits)})
for f in glob.glob(str(R / "data/polite" / f"{host.replace(':', '_')}*")): os.remove(f)
print("RESULT", "PASS" if not fails else f"FAIL {fails}"); sys.exit(1 if fails else 0)
