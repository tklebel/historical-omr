import os, sys, time, threading, tempfile, shutil
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
d = tempfile.mkdtemp(); os.environ["OMR_DATA"] = d; os.environ["OMR_NOTIFY"] = "/bin/true"; os.environ["OMR_BACKOFF_BASE_S"]="0.01"
HITS = []; MODE = {"m": None}
DIS = b"User-agent: *\nDisallow: /private\n"
class H(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append(self.path); m = MODE["m"]; ct = "text/plain"; extra = {}
        if self.path.startswith("/robots.txt"):
            if m == "301same": code, body, extra = (301, b"", {"Location": "/robots.txt?c=1"}) if self.path == "/robots.txt" else (200, DIS, {})
            elif m == "301other": code, body, extra = 301, b"", {"Location": f"http://{OTHER}/robots.txt"}
            elif m == "301noloc": code, body = 301, b""
            elif m == "loop": code, body, extra = 302, b"", {"Location": "/robots.txt"}
            elif m in ("401","403","429","410","404","500","502"): code, body = int(m), b"x"
            elif m == "html": code, body, ct = 200, b"<html>login</html>", "text/html"
            elif m == "rules_as_html_ct": code, body, ct = 200, DIS, "text/html; charset=utf-8"
            elif m == "bom": code, body = 200, b"\xef\xbb\xbf" + DIS
            elif m == "bom_ct": code, body, ct = 200, b"\xef\xbb\xbf" + DIS, "text/plain; charset=utf-8"
            elif m == "ourua": code, body = 200, b"User-agent: historical-omr\nDisallow: /\n\nUser-agent: *\nAllow: /\n"
            elif m == "empty200": code, body = 200, b""
            elif m == "close": self.wfile.write(b""); self.close_connection=True; return
            elif m == "dis_crlf": code, body = 200, b"User-agent: *\r\nDisallow: /private\r\n"
            elif m == "dis_lower": code, body = 200, b"user-agent: *\ndisallow: /private\n"
            elif m == "dis_pct": code, body = 200, b"User-agent: *\nDisallow: /priv%61te\n"
            elif m == "ws_lead": code, body = 200, b"   \n" + DIS
            else: code, body = 200, DIS
        else:
            code, body = 200, b"secret"
        self.send_response(code); self.send_header("Content-Type", ct); [self.send_header(k, v) for k, v in extra.items()]
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self, *a): pass
class H2(BaseHTTPRequestHandler):
    def do_GET(self):
        HITS.append("OTHER"+self.path); body=DIS
        self.send_response(200); self.send_header("Content-Type","text/plain"); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def log_message(self,*a): pass
srv = ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=srv.serve_forever, daemon=True).start()
srv2 = ThreadingHTTPServer(("127.0.0.1", 0), H2); threading.Thread(target=srv2.serve_forever, daemon=True).start()
host = f"127.0.0.1:{srv.server_port}"; OTHER = f"127.0.0.1:{srv2.server_port}"
open(f"{d}/allow.txt", "w").write(host + "\n" + OTHER + "\n"); os.environ["OMR_ALLOWLIST"] = f"{d}/allow.txt"
sys.path.insert(0, "/data/nfs/ruggsea/historical-omr"); import ingest.polite as p
def run(m, path="/private/score.pdf"):
    MODE["m"] = m; HITS.clear(); p._ROBOTS.clear(); shutil.rmtree(f"{d}/polite", ignore_errors=True)
    try:
        r = p.Polite(min_interval_s=0, timeout_s=3).get(f"http://{host}{path}"); out = f"FETCHED ({r.status_code}, {r.text[:10]!r})"
    except Exception as e: out = f"{type(e).__name__}: {str(e)[:110]}"
    st = p.Polite(min_interval_s=0).state(host).get("robots_path")
    print(f"{str(m):18s} {path:20s} -> {out} | robots_path={st!r} | hits={HITS}")
for m in ["301other"]: run(m)
for m in [] and ["301other","301noloc","loop","401","403","429","410","404","500","502","html","rules_as_html_ct","bom","bom_ct","ourua","empty200","close","dis_crlf","dis_lower","dis_pct","ws_lead"]:
    run(m)
run("dis_pct", "/private/x"); run(None, "/PRIVATE/x"); run(None, "/%70rivate/x")
# cache lifetimes
print("--- cache")
MODE["m"]="500"; p._ROBOTS.clear(); shutil.rmtree(f"{d}/polite", ignore_errors=True); P=p.Polite(min_interval_s=0, timeout_s=3)
print("t0 500 ->", P.get(f"http://{host}/private/a").status_code)
MODE["m"]=None
try: print("t1 rules now disallow, within retry window ->", P.get(f"http://{host}/private/a").status_code, "(cached open, expected)")
except Exception as e: print("t1", e)
exp = p._ROBOTS[host][4]-time.time(); print(f"cache expires in {exp:.0f} s")
p._ROBOTS[host] = p._ROBOTS[host][:4] + (time.time()-1,)
try: print("t2 after expiry ->", P.get(f"http://{host}/private/a").status_code)
except Exception as e: print("t2 after expiry ->", type(e).__name__, e)
print("expires in", round(p._ROBOTS[host][4]-time.time()), "s")
# Does the cache survive a change of OMR_DATA / new Polite? yes module-global
