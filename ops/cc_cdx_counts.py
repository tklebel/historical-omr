"""Count captures of the 7 walled hosts in every Common Crawl crawl through the CDX index API (Ruggero 2026-11-14 "For index of cc, option a").

usage: .venv/bin/python ops/cc_cdx_counts.py
One query per (host, crawl), newest crawl first: <crawl>-index?url=<host>&matchType=domain&output=json&fl=status,mime&limit=N.
Counts only: no page is fetched. 1 request per 2 s (registry/host_caps.tsv), Retry-After and 429/503 handled by ingest/polite.py.
A host stops once its running total passes 10,000 (stop recorded). Every request is appended to data/enumerations/cc_cdx/requests.jsonl.
Resumable: data/enumerations/cc_cdx/counts.jsonl holds one row per finished (host, crawl); summary data/enumerations/cc_cdx/summary.json.
"""
import collections, json, os, sys, tempfile, time
from pathlib import Path
R = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(R))
from ingest.polite import Polite   # noqa: E402

API = "https://index.commoncrawl.org/"
HOSTS = ["cpdl.org", "gallica.bnf.fr", "hymnary.org", "cudl.lib.cam.ac.uk", "nli.org.il", "bndigital.bn.gov.br", "musopen.org"]
CAP = 10000
OUT = R / "data/enumerations/cc_cdx"; OUT.mkdir(parents=True, exist_ok=True)


def mime_class(m):
    m = (m or "").lower()
    return "pdf" if "pdf" in m else "html" if "html" in m else "other"


def main():
    client = Polite(min_interval_s=2.0)
    reqlog = open(OUT / "requests.jsonl", "a")

    def get(url):
        for wait in (0, 30, 90, 240):   # 5xx or 429: wait (Retry-After if given, else this) and ask again; 4 tries, every try logged
            time.sleep(wait)
            t0 = time.time(); r = client.get(url)
            reqlog.write(json.dumps({"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "url": url, "status": r.status_code, "bytes": len(r.content), "seconds": round(time.time() - t0, 2), "retry_after": r.headers.get("Retry-After")}) + "\n"); reqlog.flush()
            if r.status_code < 500 and r.status_code != 429:
                return r
            time.sleep(min(int(r.headers.get("Retry-After") or 0), 600))
        return r

    crawls = sorted((c["id"] for c in get(API + "collinfo.json").json()), reverse=True)   # CC-MAIN-YYYY-WW sorts by time; a few ids differ in shape (CC-MAIN-2009-2010): keep what the API lists
    done = {}
    if (OUT / "counts.jsonl").exists():
        for l in open(OUT / "counts.jsonl"):
            r = json.loads(l); done[(r["host"], r["crawl"])] = r
    stopped = {h: next((r for (hh, _), r in done.items() if hh == h and r.get("stopped")), None) for h in HOSTS}
    out = open(OUT / "counts.jsonl", "a")
    for crawl in crawls:
        for h in HOSTS:
            if (h, crawl) in done or stopped[h]:
                continue
            total = sum(r["n"] for (hh, _), r in done.items() if hh == h)
            r = get(f"{API}{crawl}-index?url={h}&matchType=domain&output=json&fl=status,mime&limit={CAP + 1 - total}")
            if r.status_code == 404 and "No Captures" in r.text:
                rows = []
            elif r.status_code == 200:
                rows = [json.loads(l) for l in r.text.splitlines() if l.strip()]
            else:
                sys.exit(f"{h} {crawl}: status {r.status_code} {r.text[:200]}")   # fail loudly; the unit restarts and resumes
            c = collections.Counter(); ok = collections.Counter()
            for x in rows:
                c[mime_class(x.get("mime"))] += 1; ok[mime_class(x.get("mime"))] += x.get("status") == "200"
            row = {"host": h, "crawl": crawl, "n": len(rows), "status_200": sum(ok.values()), "html": c["html"], "pdf": c["pdf"], "other": c["other"], "html_200": ok["html"], "pdf_200": ok["pdf"]}
            done[(h, crawl)] = row
            if total + len(rows) > CAP:
                row["stopped"] = f"over {CAP} captures"; stopped[h] = row
            out.write(json.dumps(row) + "\n"); out.flush()
    summ = {}
    for (h, c), r in done.items():
        s = summ.setdefault(h, collections.Counter())
        for k in ("n", "status_200", "html", "pdf", "other", "html_200", "pdf_200"):
            s[k] += r[k]
        s["crawls"] += 1
    tmp = tempfile.mkstemp(dir=OUT)[1]
    Path(tmp).write_text(json.dumps({h: dict(s, stopped=stopped[h]["stopped"] if stopped[h] else None) for h, s in summ.items()}, indent=1)); os.replace(tmp, OUT / "summary.json")


if __name__ == "__main__":
    main()
