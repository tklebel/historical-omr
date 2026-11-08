"""Fetch a list of {"name","url"} files that one host refuses in bursts, from several machines (routes) in turn; logs the route that answered per file.
Routes: artemis (local curl), or any ssh alias (curl on that host, output streamed back). Each route is paced (PACE s between its requests) and backs off
BACKOFF s after a refused connection; a file is retried on whichever route is free. Atomic (.part then rename), resumable (existing files skipped), a file is
accepted only if it is non-empty and starts with "<" or an XML byte-order mark. usage: python ops/fetch_list_multiroute.py LIST.json OUTDIR ROUTE [ROUTE...]"""
import json
import os
import queue
import re
import urllib.robotparser
import subprocess
import sys
import threading
import time
from pathlib import Path

PACE, BACKOFF, MAX_TRIES = 8, 150, 12
lst, out, routes = json.load(open(sys.argv[1])), Path(sys.argv[2]), sys.argv[3:]
if len(routes) != 1:   # 11-08 Manager ruling: after a refusal we back off, we do not add machines (that dodges the rate limit)
    sys.exit("ONE route only: spreading requests over hosts to get past refusals is not allowed (D-2026-11-08-f)")
_robots = {}


def origin_allows(url: str) -> bool:
    """A Wayback URL web.archive.org/web/<ts>id_/<origin url> is the owner's page: the ORIGIN robots.txt binds (a reachable disallow is always respected;
    unreachable or 4xx = proceed). Any other URL is checked against its own host."""
    m = re.match(r"https?://web\.archive\.org/web/\d+[a-z_]*/(https?://.+)", url)
    target = m.group(1) if m else url
    host = re.match(r"(https?://[^/]+)", target).group(1)
    if host not in _robots:
        rp = urllib.robotparser.RobotFileParser(host + "/robots.txt")
        rp.read()   # urllib: 401/403 -> disallow all; this site answers 200 or 404 (checked 11-08); other errors count as allow-all
        _robots[host] = rp
    return _robots[host].can_fetch("*", target)


refused = [e["name"] for e in lst if not origin_allows(e["url"])]
if refused:
    sys.exit(f"REFUSED: the origin robots.txt disallows {len(refused)} of {len(lst)} URLs (first: {refused[0]}); nothing fetched")
out.mkdir(parents=True, exist_ok=True)
log, lock = open(out / "routes.tsv", "a"), threading.Lock()
todo = queue.Queue()
for e in lst:
    if not (out / e["name"]).exists():
        todo.put((e, 0))


def fetch(route, url, dest):
    cmd = ["curl", "-s", "-m", "90", "-o", str(dest), "-w", "%{http_code}", url]
    if route != "artemis":
        cmd = ["ssh", "-o", "ConnectTimeout=15", route, "curl -s -m 90 -w '\\n%{http_code}' '" + url + "'"]
        p = subprocess.run(cmd, capture_output=True)
        body, _, code = p.stdout.rpartition(b"\n")
        dest.write_bytes(body)
        return code.decode().strip()
    return subprocess.run(cmd, capture_output=True, text=True).stdout.strip()


def worker(route):
    while True:
        try:
            e, tries = todo.get_nowait()
        except queue.Empty:
            return
        dest = out / (e["name"] + ".part")
        code = fetch(route, e["url"], dest)
        ok = code == "200" and dest.exists() and dest.stat().st_size > 0 and (dest.read_bytes()[:1] == b"<" or dest.read_bytes()[:2] in (b"\xff\xfe", b"\xfe\xff") or dest.read_bytes()[:3] == b"\xef\xbb\xbf")   # XML: plain, UTF-16 BOM (some MEI files are UTF-16) or UTF-8 BOM
        with lock:
            log.write(f"{e['name']}\t{route}\t{code}\t{dest.stat().st_size if dest.exists() else 0}\t{'ok' if ok else 'fail'}\t{time.strftime('%FT%TZ', time.gmtime())}\n")
            log.flush()
        if ok:
            os.replace(dest, out / e["name"])
            time.sleep(PACE)
        else:
            dest.unlink(missing_ok=True)
            if tries + 1 < MAX_TRIES:
                todo.put((e, tries + 1))
            time.sleep(BACKOFF if code in ("000", "429", "503") else PACE)


threads = [threading.Thread(target=worker, args=(r,)) for r in routes]
[t.start() for t in threads]
[t.join() for t in threads]
print("done", len([p for p in out.glob("*.mei")]), "of", len(lst))
