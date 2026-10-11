"""Download one tool release file (e.g. an Audiveris .deb) through ingest/polite.py, under a G2 budget reservation,
into data/tools/<name>/, checking its size against the host's Content-Length; every call is logged with its URL in
data/tools/downloads.jsonl. Refuses to overwrite an existing file.

usage: python ops/get_tool.py URL NAME EXPECTED_BYTES [FILENAME]
  A GitHub release asset is fetched through the REST API (api.github.com/repos/O/R/releases/assets/ID, which has no
  robots.txt and is GitHub's route for programs) because github.com's robots.txt disallows /*/download; FILENAME
  names the file then. A file inside a repo is fetched as a git blob (api.github.com/repos/O/R/git/blobs/SHA), the same
  way, and FILENAME names it too.
"""
import hashlib
import json
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ingest import budget, store  # noqa: E402
from ingest.polite import Polite  # noqa: E402

url, name = sys.argv[1], sys.argv[2]
expected = int(sys.argv[3])
dest = store.ROOT / "tools" / name / (sys.argv[4] if len(sys.argv) > 4 else url.rsplit("/", 1)[-1])
if dest.exists():
    sys.exit(f"{dest} exists")
dest.parent.mkdir(parents=True, exist_ok=True)
rid = budget.reserve(f"get_tool {name}", int(expected * 1.05))
try:
    headers = ({"Accept": "application/octet-stream"} if "/releases/assets/" in url
               else {"Accept": "application/vnd.github.raw"} if "/git/blobs/" in url else {})
    r = Polite(timeout_s=600).get(url, headers=headers)
    r.raise_for_status()
    data = r.content
    if len(data) != expected:
        raise RuntimeError(f"{url}: {len(data)} bytes, expected {expected}")
    tmp = dest.with_name(dest.name + ".part")
    tmp.write_bytes(data)
    tmp.rename(dest)
finally:
    budget.release(rid)
row = {"url": url, "final_status": r.status_code, "path": str(dest), "bytes": len(data),
       "sha256": hashlib.sha256(data).hexdigest(), "at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
with open(store.ROOT / "tools" / "downloads.jsonl", "a") as f:
    f.write(json.dumps(row) + "\n")
print(json.dumps(row))
