"""The only way a search or counting worker touches the web: one robots-aware GET through ingest/polite.py.

Discovery cannot use the download allowlist (the hosts are not known yet), so every host is allowed here; everything
else is polite.py unchanged: robots.txt read first (redirects followed, a reachable "Disallow" refuses, an absent one
proceeds), 1 request/s per host shared across processes, backoff and trip on 403/429/503. Every call, refused or not,
is appended to data/polite/probe_log.jsonl with the caller's GRID_TASK (the grid cell), so a batch's results can be
checked against what that cell actually requested.

usage: uv run python ops/probe.py URL [--max-bytes N] [--out FILE]
  prints one JSON line {"url", "status", "final_url", "content_type", "bytes", "robots_path"} then up to N bytes of the
  body (default 4000; 0 = headers only). --out FILE writes the raw body (binary-safe, whole, or the first N bytes
  if --max-bytes is given) to FILE instead of printing it, atomically; used to save acquire samples. Exit 0 on any HTTP answer, 3 when refused (robots, trip), 4 on network error.
"""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ingest import polite  # noqa: E402


class AnyHost:
    def __contains__(self, host):
        return True


MUSIC_TERMS = re.compile(r"music|midi|musicxml|partitur|musik|música|musique|musica|sheet music", re.I)


def log(row: dict):
    with open(polite.DATA / "polite" / "probe_log.jsonl", "a") as f:
        f.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), **row,
                            "task": os.environ.get("GRID_TASK")}) + "\n")   # grid cell that made the call (pi-grid env)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--max-bytes", type=int, default=None)
    ap.add_argument("--out")
    a = ap.parse_args()
    polite.allowed_hosts = AnyHost   # discovery: any host, every other rule unchanged
    p = polite.Polite(timeout_s=30)
    host = urlsplit(a.url).netloc
    try:
        r = p.get(a.url)
    except polite.Refused as e:
        log({"url": a.url, "refused": str(e), "robots_path": p.state(host).get("robots_path")})
        print(json.dumps({"url": a.url, "refused": str(e)}))
        sys.exit(3)
    except requests.RequestException as e:
        log({"url": a.url, "error": type(e).__name__})
        print(json.dumps({"url": a.url, "error": f"{type(e).__name__}: {e}"[:300]}))
        sys.exit(4)
    row = {"url": a.url, "status": r.status_code, "final_url": r.url, "content_type": r.headers.get("Content-Type"),
           "bytes": len(r.content), "robots_path": p.state(urlsplit(r.url).netloc).get("robots_path"),
           "music_terms": len(MUSIC_TERMS.findall(r.content[:400000].decode("utf-8", "replace")))}
    log(row)
    print(json.dumps(row))
    if a.out:
        tmp = Path(a.out).with_name(f".{Path(a.out).name}.tmp")
        tmp.write_bytes(r.content if a.max_bytes is None else r.content[:a.max_bytes])
        os.replace(tmp, a.out)
    elif a.max_bytes != 0:
        print(r.content[:4000 if a.max_bytes is None else a.max_bytes].decode("utf-8", "replace"))


if __name__ == "__main__":
    main()
