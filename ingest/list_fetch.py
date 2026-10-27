"""`list` adapter: download a fixed list of files from one host, for sites with no repository API (one link per file).

The list is a JSON file of {"name", "url"} built from the site's own listing page. Sizes are not published, so each
file is sized first from its Content-Length (a GET whose body is not read, through ingest/polite.py like every
request); a file without one is refused unless its list entry gives "max_bytes" (an image rendered on the fly, e.g. IIIF):
then max_bytes is the reservation and the download cap, and the real size goes to the ledger. A 404 is
left out and listed in .fetch.json as missing_404. Then the plan goes to archive_fetch.fetch_files: budget reservation (G2),
verify every file, ledger row per file, atomic rename to data/raw/<host>/<ident>@<sha12 of the list>/.
The rev is the hash of the list, so a changed listing is a new destination and a finished one is never overwritten.

usage: python -m ingest.list_fetch [--list] HOST IDENT LIST.json
"""
import hashlib
import json
import sys
import time
from pathlib import Path
from urllib.parse import urlsplit

from ingest.archive_fetch import Item, Plan, _get, _require_allowed, describe, fetch_files
from ingest.polite import Polite

RESERVE_FACTOR = 1.2   # headroom over the summed Content-Length


def list_plan(host: str, ident: str, list_path: Path, client: Polite) -> Plan:
    entries = json.loads(list_path.read_text())
    names = [Path(e["name"]).name for e in entries]
    if len(set(names)) != len(names):
        raise ValueError(f"{list_path}: duplicate file names")
    if {urlsplit(e["url"]).netloc for e in entries} - {host, f"www.{host}"}:
        raise ValueError(f"{list_path}: urls outside {host}")
    _require_allowed(*[e["url"] for e in entries])
    items, missing = [], []
    for name, e in zip(names, entries):
        for attempt in range(3):   # a transient 5xx is retried; the third one still raises below
            r = _get(client, e["url"], stream=True, headers={"Accept-Encoding": "identity"})
            r.close()
            if r.status_code < 500:
                break
            time.sleep(30 * (attempt + 1))
        if r.status_code == 404:   # a dead link on the host's own listing: recorded, not fetched
            missing.append(name)
            continue
        if r.status_code == 200 and not r.headers.get("Content-Length") and e.get("max_bytes"):
            items.append(Item(name, int(e["max_bytes"]), e["url"], exact=False))   # rendered on the fly: capped, not sized
            continue
        if r.status_code != 200 or not r.headers.get("Content-Length"):
            raise RuntimeError(f"{name}: HTTP {r.status_code}, Content-Length {r.headers.get('Content-Length')!r}")
        items.append(Item(name, int(r.headers["Content-Length"]), e["url"]))
    rev = hashlib.sha256(list_path.read_bytes()).hexdigest()[:12]
    return Plan("list", host, ident, rev, items, int(RESERVE_FACTOR * sum(i.size for i in items)),
                {"list": str(list_path), "n": len(items), "missing_404": missing})


if __name__ == "__main__":
    args = sys.argv[1:]
    dry = args[:1] == ["--list"]
    host, ident, list_path = args[dry:]
    client = Polite()
    plan = list_plan(host, ident, Path(list_path), client)
    print(describe(plan))
    if not dry:
        print(fetch_files(plan, client))
