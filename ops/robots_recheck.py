"""Re-check past fetches against the RFC 9309 matcher in ingest/polite.py.

Reads data/polite/probe_log.jsonl (the only log of fetched URLs with HTTP statuses; the ledgers under data/ledger
record Hugging Face file names, not URLs), fetches ONLY the robots.txt of each host it contains (through polite's
own robots reader: paced 1 req/s per host, redirects checked), and prints every logged status-200 fetch (the URL
asked for and the final URL after redirects) that the matcher now refuses.

usage: uv run python ops/robots_recheck.py [path/to/probe_log.jsonl]
Polite's lock and state files go to a scratch dir (OMR_DATA is set to a temp dir), not to data/.
"""
import json
import os
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit

os.environ["OMR_DATA"] = tempfile.mkdtemp(prefix="robots_recheck_")
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ingest import polite  # noqa: E402


class AnyHost:
    def __contains__(self, host):
        return True


polite.allowed_hosts = AnyHost
log = Path(sys.argv[1] if len(sys.argv) > 1 else polite.PROJECT / "data/polite/probe_log.jsonl")
fetched = [json.loads(line) for line in log.read_text().splitlines()]
fetched = [r for r in fetched if r.get("status") == 200]
urls = defaultdict(set)  # (scheme, host) -> urls fetched with a 200
for r in fetched:
    for u in {r["url"], r.get("final_url") or r["url"]}:
        parts = urlsplit(u)
        urls[(parts.scheme, parts.netloc)].add(u)

client = polite.Polite(timeout_s=30)
refused, unreadable = [], []
for (scheme, host), us in sorted(urls.items()):
    robots, note, readable = client._fetch_robots(host, scheme)
    if not readable:
        unreadable.append((host, note))
    elif robots is not None:
        refused += [(host, u) for u in sorted(us) if not robots.allows(u)]
print(f"{len(fetched)} logged 200 fetches, {len(urls)} hosts, {len(refused)} URLs the new matcher refuses, "
      f"{len(unreadable)} hosts whose robots.txt is unreadable now")
for host, u in refused:
    print("REFUSED", u)
for host, note in unreadable:
    print("UNREADABLE", host, note)
