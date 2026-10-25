"""One number per call, for the trainboard spec (trainboard/collector/specs/historical-omr.yaml). Read-only and fast:
reads the download ledgers (status "done" rows), the storage budget cache and stored test-tier eval results; never
walks the image tree.

usage: python3 ops/board.py books|pages <library> | disk <library> | gb | ned <model> <eval_set>
       python3 ops/board.py bsb_requests done|total|per_hour | funnel <state> | stage1b <arm> <seed>
Live counts for bsb_mdz and internet_archive come from the page images on disk (one flat directory each, 0.3 s and 2.6 s),
not from the listing ledgers, which stopped changing when the listing finished.
"""
import os
import time
import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"


def done(stage: str) -> int:
    """Distinct items with a "done" row in a stage ledger (a retried item has several rows)."""
    keys = set()
    for p in (DATA / "ledger" / stage).glob("*.jsonl"):
        for line in open(p):
            if '"status": "done"' in line:
                keys.add(line[9:line.index('"', 10)])  # the "item" field, always first
    return len(keys)


IMG = DATA / "pagecls" / "img"
BSB_SAMPLE_START = 9780    # page images on disk when sample unit omr-bsb-k20-1 started (STATE.md, 2026-10-22)
BSB_SAMPLE_TOTAL = 18356   # pages that unit has to fetch


def images(lib: str) -> tuple[set, int, int]:
    """(book ids, page count, bytes) from the .jpg files in data/pagecls/img/<lib>/; file name is <book>_<page>.jpg."""
    books, n, size = set(), 0, 0
    with os.scandir(IMG / lib) as it:
        for e in it:
            if e.name.endswith(".jpg"):
                books.add(e.name[:-4].rsplit("_", 1)[0]); n += 1; size += e.stat().st_size
    return books, n, size


what = sys.argv[1]
if what in ("books", "pages") and sys.argv[2] in ("bsb_mdz", "internet_archive"):
    books, n, _ = images(sys.argv[2])
    print(len(books) if what == "books" else n)
elif what == "disk":
    print(round(images(sys.argv[2])[2] / 1e9, 1))
elif what == "bsb_requests":
    _, n, _ = images("bsb_mdz")
    fails = len(set(open(IMG / "bsb_mdz.fail.jsonl").read().splitlines()))   # skipped pages, also requests made
    d = n - BSB_SAMPLE_START + fails
    if sys.argv[2] == "done":
        print(d)
    elif sys.argv[2] == "total":
        print(BSB_SAMPLE_TOTAL)
    else:   # pages per hour over the last 6 h, from the newest file times
        cut = time.time() - 6 * 3600
        with os.scandir(IMG / "bsb_mdz") as it:
            print(round(sum(1 for e in it if e.name.endswith(".jpg") and e.stat().st_mtime >= cut) / 6, 1))
elif what == "funnel":   # number of source candidates in one state, read from the funnel counts script output
    import re, subprocess
    text = subprocess.run([str(DATA.parent / ".venv/bin/python"), str(DATA.parent / "ops/funnel_counts.py")], capture_output=True, text=True, check=True).stdout
    print(int(re.search(rf"'{sys.argv[2]}': (\d+)", text).group(1)) if sys.argv[2] != "candidates" else int(text.split()[0]))
elif what == "stage1b":   # mean OMR-NED over the 3 seeds of one size; refuses unless all 3 seeds are scored
    runs = [DATA.parent / f"train/runs/stage1b.pdmx.n{sys.argv[2]}.s{s}/score.olimpic-scanned.tuning.json" for s in range(3)]
    scores = [json.loads(r.read_text())["omr_ned"] for r in runs if r.exists()]
    if len(scores) != 3:
        sys.exit(f"only {len(scores)} of 3 seeds scored")
    print(round(sum(scores) / 3, 4))
elif what in ("books", "pages"):
    print(done(f"scans_{'items' if what == 'books' else 'pages'}_{sys.argv[2]}"))
elif what == "gb":   # baseline du + bytes released since + bytes the running BSB fetcher wrote since (it releases only when it ends)
    b = json.loads((DATA / "budget" / "baseline.json").read_text())
    released = sum(r["bytes"] for r in map(json.loads, (DATA / "budget" / "releases.jsonl").read_text().splitlines()) if r["at"] >= b["at"])
    with os.scandir(IMG / "bsb_mdz") as it:
        fetching = sum(e.stat().st_size for e in it if e.name.endswith(".jpg") and e.stat().st_mtime >= b["at"])
    print(round((b["bytes"] + released + fetching) / 1e9, 1))
elif what == "ned":
    print(round(json.loads((DATA / "eval" / "results" / sys.argv[2] / f"{sys.argv[3]}.test.json").read_text())["omr_ned"], 4))
else:
    sys.exit(__doc__)
