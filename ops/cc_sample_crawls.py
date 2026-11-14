"""Sample crawls for the walled-host counts (Manager 2026-11-14, option B): one crawl per year, newest first, through the same bulk index reader.

usage: .venv/bin/python ops/cc_sample_crawls.py [--years 2025 2024 ...]
For each year the first candidate crawl id whose cc-index-table.paths.gz exists on data.commoncrawl.org is read (cc_walled_hosts.py, resumable).
Counts per crawl: data/enumerations/walled_cc_by_crawl.json. An estimate across crawls, never a total.
"""
import argparse, gzip, subprocess, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ingest.polite import Polite

R = Path(__file__).resolve().parent.parent
BASE = "https://data.commoncrawl.org/"
CANDIDATES = {y: [f"CC-MAIN-{y}-{w:02d}" for w in (50, 47, 45, 43, 40, 38)] for y in range(2018, 2026)}

ap = argparse.ArgumentParser(); ap.add_argument("--years", type=int, nargs="+", default=sorted(CANDIDATES, reverse=True)); a = ap.parse_args()
client = Polite(min_interval_s=1.0)
for y in a.years:
    for c in CANDIDATES[y]:
        r = client.get(f"{BASE}crawl-data/{c}/cc-index-table.paths.gz")
        if r.status_code == 200:
            print(y, "using", c, flush=True)
            subprocess.run([sys.executable, str(R / "ops/cc_walled_hosts.py"), c], check=True, cwd=R)
            break
        print(y, c, "status", r.status_code, flush=True)
