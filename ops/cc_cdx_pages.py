"""Page counts of the 7 walled hosts in every Common Crawl crawl, CDX API showNumPages (Manager go 2026-11-15; counts only, no page fetched).

usage: .venv/bin/python ops/cc_cdx_pages.py
One query per (host, crawl) over every crawl in collinfo.json: <crawl>-index?url=<host>&matchType=domain&showNumPages=true&output=json
-> {"pages","pageSize","blocks"}; a block holds up to ~3,000 index lines, so blocks x 3,000 is an upper bound of captures at that resolution.
1 request per 2 s (registry/host_caps.tsv 0.5); every request appended to data/enumerations/cc_cdx_pages/requests.jsonl.
Output data/enumerations/cc_cdx_pages/pages.jsonl (one row per finished (host, crawl); counts.jsonl of cc_cdx_counts.py is untouched).
Resumable: a row is written only after an answer parsed; 4 failed tries on one request exit non-zero and the unit restarts and redoes that pair.
"""
import json, sys, time
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from ingest.polite import Polite   # noqa: E402

API = "https://index.commoncrawl.org/"
HOSTS = ["cpdl.org", "gallica.bnf.fr", "hymnary.org", "cudl.lib.cam.ac.uk", "nli.org.il", "bndigital.bn.gov.br", "musopen.org"]
OUT = R / "data/enumerations/cc_cdx_pages"; OUT.mkdir(parents=True, exist_ok=True)


def main():
    client = Polite(min_interval_s=2.0)
    reqlog = open(OUT / "requests.jsonl", "a")

    def get(url):
        for wait in (0, 30, 90, 240):
            time.sleep(wait)
            t0 = time.time(); r = client.get(url)
            reqlog.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "url": url, "status": r.status_code, "bytes": len(r.content), "seconds": round(time.time() - t0, 2)}) + "\n"); reqlog.flush()
            if r.status_code < 500 and r.status_code != 429:
                return r
            time.sleep(min(int(r.headers.get("Retry-After") or 0), 600))
        return r

    crawls = sorted((c["id"] for c in get(API + "collinfo.json").json()), reverse=True)
    done = set()
    if (OUT / "pages.jsonl").exists():
        done = {(r["host"], r["crawl"]) for r in map(json.loads, open(OUT / "pages.jsonl"))}
    out = open(OUT / "pages.jsonl", "a")
    for crawl in crawls:
        for h in HOSTS:
            if (h, crawl) in done:
                continue
            r = get(f"{API}{crawl}-index?url={h}&matchType=domain&showNumPages=true&output=json")
            if r.status_code == 404 and "No Captures" in r.text:
                a = {"pages": 0, "pageSize": 5, "blocks": 0}
            elif r.status_code == 200:
                a = json.loads(r.text)
            else:
                sys.exit(f"{h} {crawl}: status {r.status_code} {r.text[:200]}")
            out.write(json.dumps({"host": h, "crawl": crawl, **a}) + "\n"); out.flush()


if __name__ == "__main__":
    main()
