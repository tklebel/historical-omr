"""Audit 6 robots probe: Polite end to end with a fake server (no network). Each case: robots body -> URL -> fetched?"""
import os, sys, tempfile, importlib
d = tempfile.mkdtemp(); os.environ["OMR_DATA"] = d
al = os.path.join(d, "allow.txt"); open(al, "w").write("h.example\n"); os.environ["OMR_ALLOWLIST"] = al
sys.path.insert(0, "/data/nfs/ruggsea/historical-omr")
import requests
from ingest import polite

class R:
    def __init__(s, code, body, ctype="text/plain"): s.status_code, s.content, s.headers = code, body, {"Content-Type": ctype}
    @property
    def text(s): return s.content.decode("utf-8", "replace")

def run(name, body, url, ctype="text/plain"):
    importlib.reload(polite); polite.Polite._wait_turn = lambda self, h: None
    hits = []
    def get(self, u, **kw):
        if u.endswith("/robots.txt"): return R(200, body, ctype)
        hits.append(u); return R(200, b"ok")
    requests.Session.get = get
    p = polite.Polite()
    try: p.get(url); out = "FETCHED"
    except polite.Refused as e: out = "refused: " + str(e)[:70]
    print(f"{name:34s} {out}")

U = b"User-agent: *\n"
run("BOM utf-8, Disallow /x", b"\xef\xbb\xbf" + U + b"Disallow: /x\n", "https://h.example/x/1")
run("BOM utf-8 CRLF", b"\xef\xbb\xbfUser-agent: *\r\nDisallow: /x\r\n", "https://h.example/x/1")
run("UTF-16 LE BOM", ("﻿User-agent: *\nDisallow: /x\n").encode("utf-16-le"), "https://h.example/x/1")
run("double BOM", b"\xef\xbb\xbf\xef\xbb\xbf" + U + b"Disallow: /x\n", "https://h.example/x/1")
run("BOM + named agent group", b"\xef\xbb\xbfUser-agent: historical-omr\nDisallow: /\n", "https://h.example/a")
run("wildcard /*/tree/ (github style)", U + b"Disallow: /*/tree/\n", "https://h.example/OpenScore/Lieder/tree/main/data")
run("wildcard /*?action=", U + b"Disallow: /*?action=\n", "https://h.example/wiki/X?action=raw")
run("wildcard *.pdf$", U + b"Disallow: /*.pdf$\n", "https://h.example/f/a.pdf")
run("Allow / before Disallow /p", U + b"Allow: /\nDisallow: /p\n", "https://h.example/p/1")
run("Allow /p/ok longer than Disallow /p", U + b"Disallow: /p\nAllow: /p/ok\n", "https://h.example/p/ok")
run("plain Disallow /x (control)", U + b"Disallow: /x\n", "https://h.example/x/1")
run("text/html content type robots", U + b"Disallow: /x\n", "https://h.example/y", "text/html")
run("leading blank+comment then rules", b"\n# c\n" + U + b"Disallow: /x\n", "https://h.example/x/1")
run("crawl-delay ours", b"User-agent: historical-omr\nCrawl-delay: 30\n", "https://h.example/a")
run("UA token case HISTORICAL-OMR", b"User-agent: HISTORICAL-OMR\nDisallow: /\n", "https://h.example/a")
run("UA with version token", b"User-agent: historical-omr/0.1\nDisallow: /\n", "https://h.example/a")
