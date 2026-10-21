"""Fetch the ledgered page images (1500 px, from the scans_pages ledgers) for the page classifier, politely, resumable.
usage: fetch_pages.py <bsb_mdz|internet_archive> <threads> [min seconds between requests, default 1] [pages per book]
With 'pages per book' k only k evenly spaced pages of each book are fetched (classify a book from a sample, then fetch the rest of music books).
Threads only overlap the slow answers; polite.py still spaces the requests per host.
Order is a fixed shuffle (seed 0), so any prefix is a random sample of the library. Files land in data/pagecls/img/<lib>/<item>.jpg
(written to .part, then renamed). A non-200 answer is recorded in fail.jsonl and skipped; a refused or tripped host stops the run loudly."""
import json, os, random, sys, threading, concurrent.futures as cf
import requests
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
from ingest import polite

R = Path(__file__).resolve().parent.parent.parent
lib = sys.argv[1]
rows = [json.loads(l) for l in open(R / f"data/ledger/scans_pages_{lib}/w0.jsonl")]
rows = [r for r in rows if r["status"] == "done"]
if os.environ.get("BOOKS_FILE"):  # only these books (item_id per line), e.g. the books the classifier found to be music
    keep = set(open(os.environ["BOOKS_FILE"]).read().split())
    rows = [r for r in rows if r["item_id"] in keep]
if len(sys.argv) > 4:
    k, books = int(sys.argv[4]), {}
    for r in rows:
        books.setdefault(r["item_id"], []).append(r)
    rows = [pages[round(j * (len(pages) - 1) / max(k - 1, 1))] for pages in map(lambda b: sorted(b, key=lambda r: r["page_index"]), books.values())
            for j in range(min(k, len(pages)))]
    rows = list({r["item"]: r for r in rows}.values())
random.Random(0).shuffle(rows)
d = R / "data/pagecls/img" / lib
d.mkdir(parents=True, exist_ok=True)
fails = open(R / f"data/pagecls/img/{lib}.fail.jsonl", "a")
polite.TRIP_AFTER = int(os.environ.get("TRIP_AFTER", polite.TRIP_AFTER))  # BSB run: 2, so two 429s in a row stop the host for the day
p = polite.Polite(min_interval_s=float(sys.argv[3]) if len(sys.argv) > 3 else 1.0)
n, lock = [0], threading.Lock()


def fetch(i_r):
    i, r = i_r
    f = d / (r["item"].replace("#", "_") + ".jpg")
    if f.exists():
        return
    try:
        resp = p.get(r["image_url"])
    except requests.exceptions.RequestException:  # timeouts, resets, short reads: log and move on
        why = "timeout"
    else:
        why = None if resp.status_code == 200 and len(resp.content) >= 2000 else f"status {resp.status_code}, {len(resp.content)} bytes"
    with lock:
        if why:
            fails.write(json.dumps({"item": r["item"], "why": why}) + "\n"); fails.flush()
            return
    part = f.with_suffix(f".{threading.get_ident()}.part")
    part.write_bytes(resp.content)
    part.rename(f)
    with lock:
        n[0] += 1
        if n[0] % 500 == 0:
            print(f"{n[0]} new, position {i + 1} of {len(rows)}", flush=True)


with cf.ThreadPoolExecutor(int(sys.argv[2])) as ex:
    list(ex.map(fetch, enumerate(rows)))   # a refused or tripped host raises here and stops the run
print(f"done: {n[0]} new of {len(rows)}")
