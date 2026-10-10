import os, sys, time, threading, tempfile
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
T = sys.argv[1]; d = tempfile.mkdtemp(); os.environ["OMR_DATA"] = d
HITS = []
MODE = {"m": None}
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append(self.path); extra = {}
        if self.path == "/robots.txt" and MODE["m"] == "301":
            code, body, extra = 301, b"", {"Location": "/robots.txt?canonical=1"}
        elif self.path == "/robots.txt" and MODE["m"] == "429":
            code, body = 429, b"slow down"
        elif self.path.startswith("/robots.txt"):
            code, body = 200, b"User-agent: *\nDisallow: /private\n"
        else:
            code, body = 200, b"secret"
        self.send_response(code); [self.send_header(k, v) for k, v in extra.items()]
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
host = f"127.0.0.1:{srv.server_port}"
open(f"{d}/allow.txt", "w").write(host + "\n"); os.environ["OMR_ALLOWLIST"] = f"{d}/allow.txt"
sys.path.insert(0, T); import ingest.polite as p
for m in [None, "301", "429"]:
    MODE["m"] = m; HITS.clear()
    import shutil; shutil.rmtree(f"{d}/polite", ignore_errors=True)
    try:
        r = p.Polite(min_interval_s=0).get(f"http://{host}/private/score.pdf"); out = f"FETCHED disallowed path (status {r.status_code}, body {r.text!r})"
    except p.Refused as e:
        out = f"REFUSED: {e}"
    print(f"robots mode={m}: {out}; server saw {HITS}")
