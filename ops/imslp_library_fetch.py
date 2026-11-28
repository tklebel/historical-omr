"""T46: fetch the public-domain scans that IMSLP links to at libraries (D-2026-11-28-k). Resumable, idempotent.

usage: python ops/imslp_library_fetch.py landing|fetch [HOST ...]     (run under systemd-run, MemoryMax=8G, nice 19, cores 200-231)

Everything goes under data/scans/imslp-library/<host>/ and never into a training list (see README.md there).
- Every request goes through ingest.polite.Polite (robots first; a Disallow = Refused = recorded and skipped).
  Net.get writes one row per request to data/scans/imslp-library/requests.jsonl (the log the manifest is compared with).
- Every byte goes through budget.reserve (worst case per item) and budget.release(actual).
- Files: .part then rename; an existing file is skipped (and its manifest row is rebuilt if missing).
- One manifest row per stored file in manifest.jsonl: host, source URL, sha256, bytes, rights, imslp file ids, fetch time, robots path.
Input: data/olimpic-imslp/t58_cache/file_*.json (IMSLP page -> library URL per file), library_resolution_b.tsv (manifest URLs, licence).
"""
import csv, hashlib, html, json, os, re, sys, threading, time, glob
from pathlib import Path
from urllib.parse import urlsplit, quote, urljoin

PROJECT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT))
from ingest import budget, polite  # noqa: E402

OUT = polite.DATA / "scans" / "imslp-library"
CACHE = polite.DATA / "olimpic-imslp" / "t58_cache"
TSV = polite.DATA / "olimpic-imslp" / "library_resolution_b.tsv"
REQ_LOG, MANIFEST, ITEMS, SKIPS = (OUT / n for n in ("requests.jsonl", "manifest.jsonl", "items.jsonl", "skips.jsonl"))
PAGE_RESERVE = 20_000_000
MAX_PAGES = 400
_lock = threading.Lock()
IMG_MAGIC = (b"\xff\xd8\xff", b"\x89PNG", b"II*\x00", b"MM\x00*", b"%PDF")


class ChallengeWall(Exception):
    pass


def now():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def append(path: Path, row: dict):
    with _lock, open(path, "a") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


def rows(path: Path):
    return [json.loads(l) for l in path.read_text().splitlines()] if path.exists() else []


class Net:
    """Polite + one log row per request (also for refused ones)."""
    def __init__(self):
        self.p = polite.Polite()

    def get(self, url: str, kind: str, **kw):
        host = urlsplit(url).netloc
        t0 = time.time()
        row = {"t": now(), "host": host, "url": url, "kind": kind}
        try:
            r = self.p.get(url, **kw)
        except polite.Refused as e:
            append(REQ_LOG, dict(row, status=None, outcome=f"refused: {e}"[:300], bytes=0))
            raise
        except Exception as e:
            append(REQ_LOG, dict(row, status=None, outcome=f"error: {type(e).__name__} {e}"[:300], bytes=0))
            raise
        st = self.p.state(polite.budget_host(host))
        append(REQ_LOG, dict(row, status=r.status_code, outcome="ok" if r.status_code == 200 else f"http {r.status_code}", bytes=len(r.content),
                             seconds=round(time.time() - t0, 3), robots_path=self.p.state(host).get("robots_path"), rate=st.get("rate", 1.0),
                             crawl_delay=self.p.state(host).get("crawl_delay", 0.0)))
        return r


def skip(host, ids, reason, url=None):
    append(SKIPS, {"t": now(), "host": host, "imslp_files": ids, "url": url, "reason": reason})


# ---- input -----------------------------------------------------------------------------------------------------
def load_links():
    """imslp_file -> {lib_url, licence, notes, landing_host}"""
    tsv = {r["imslp_file"]: r for r in csv.DictReader(open(TSV), delimiter="\t")}
    out = {}
    for f in sorted(glob.glob(str(CACHE / "file_*.json"))):
        d = json.load(open(f))
        i = d.get("info") or {}
        fid = d["file"]
        r = tsv.get(fid, {})
        lic = (r.get("licence") or "").replace("\xa0", " ").replace("mrg]", "").strip()
        out[fid] = {"lib_url": html.unescape(i.get("lib_url") or ""), "licence": lic, "state": r.get("state", ""),
                    "source_library": r.get("source_library", ""), "title": d.get("title")}
    return out


# ---- storing ---------------------------------------------------------------------------------------------------
def have_manifest_rows():
    return {r["path"] for r in rows(MANIFEST)}


def store(net: Net, host: str, item: str, name: str, url: str, kind: str, ids: list, rights: str, done: set):
    """Fetch one file to data/scans/imslp-library/<host>/<item>/<name>; skip when present. Returns bytes stored (0 if skipped)."""
    dest = OUT / host / item / name
    rel = str(dest.relative_to(polite.DATA))
    if dest.exists():
        if rel not in done:  # file from an interrupted run without its manifest row
            b = dest.read_bytes()
            append(MANIFEST, {"host": host, "url": url, "path": rel, "sha256": hashlib.sha256(b).hexdigest(), "bytes": len(b), "rights": rights,
                              "imslp_files": ids, "fetched_at": now(), "robots_path": net.p.state(host).get("robots_path"),
                              "note": "file existed without a manifest row; fetch time is the row time"})
            done.add(rel)
        return 0
    dest.parent.mkdir(parents=True, exist_ok=True)
    rid = budget.reserve(f"T46 {host}/{item}", PAGE_RESERVE)
    actual = 0
    try:
        r = net.get(url, kind)
        if r.status_code != 200:
            raise ValueError(f"http {r.status_code}")
        b = r.content
        if b[:600].lower().find(b"making sure you") >= 0 and b.lstrip().lower().startswith(b"<!doctype html"):
            raise ChallengeWall("proof-of-work bot challenge page instead of the image; not solved, host skipped")
        if not b.startswith(IMG_MAGIC):
            raise ValueError(f"not an image or PDF: {b[:20]!r}")
        part = dest.with_name(dest.name + ".part")
        part.write_bytes(b)
        os.replace(part, dest)
        actual = len(b)
        append(MANIFEST, {"host": host, "url": url, "path": rel, "sha256": hashlib.sha256(b).hexdigest(), "bytes": actual, "rights": rights,
                          "imslp_files": ids, "fetched_at": now(), "robots_path": net.p.state(host).get("robots_path"),
                          "content_type": r.headers.get("Content-Type")})
        done.add(rel)
    finally:
        budget.release(rid, actual)
    return actual


def flat(v):
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return "; ".join(flat(x) for x in v)
    if isinstance(v, dict):
        return "; ".join(flat(x) for k, x in v.items() if k not in ("@language", "language"))
    return "" if v is None else str(v)


# ---- adapters ---------------------------------------------------------------------------------------------------
def iiif_item(net, host, manifest_url, ids, imslp_licence, size, done, item=None):
    """IIIF presentation v2/v3 manifest -> page images through the manifest's own image service (never /download/)."""
    item = item or re.sub(r"\W+", "_", manifest_url.split("://")[1])[:80]
    if any(r.get("item") == item and r.get("complete") for r in rows(ITEMS)):
        return
    m = net.get(manifest_url, "manifest").json()
    rights = " | ".join(flat(m.get(k)) for k in ("license", "rights") if m.get(k))   # attribution is a credit line, not a rights statement
    rights += " | ".join([""] + [f"{flat(e.get('label'))}: {flat(e.get('value'))}" for e in m.get("metadata", [])
                                 if re.search(r"right|licen|copyright|nutzung|access|recht", flat(e.get("label")), re.I)])
    rights = rights.strip(" |") or f"Public Domain per IMSLP page (IMSLP file {','.join(ids)}; IMSLP licence text: {imslp_licence or 'Public Domain'})"
    title = flat(m.get("label"))
    meta = {flat(e.get("label")): flat(e.get("value")) for e in m.get("metadata", [])}
    pages = []
    cvs = (m.get("sequences") or [{}])[0].get("canvases") or m.get("items") or []
    for cv in cvs[:MAX_PAGES]:
        if "images" in cv:
            res = cv["images"][0]["resource"]
            svc = res.get("service")
            svc = svc[0] if isinstance(svc, list) else svc
            sid = (svc or {}).get("@id") or (svc or {}).get("id")
        else:
            body = cv["items"][0]["items"][0]["body"]
            svc = body.get("service")
            svc = svc[0] if isinstance(svc, list) and svc else svc
            sid = (svc or {}).get("@id") or (svc or {}).get("id")
        if sid:
            pages.append(f"{sid.rstrip('/')}/full/{size}/0/default.jpg")
    total = 0
    for n, u in enumerate(pages, 1):
        total += store(net, host, item, f"p{n:04d}.jpg", u, "image", ids, rights, done)
    append(ITEMS, {"t": now(), "host": host, "item": item, "manifest_url": manifest_url, "title": title, "metadata": meta, "imslp_files": ids,
                   "pages_in_manifest": len(cvs), "pages_fetched": len(pages), "bytes_this_run": total, "complete": True, "rights": rights})


def ia_item(net, host, iid, ids, imslp_licence, done):
    """archive.org: metadata JSON, then the page images the item's own BookReader serves (same route as ingest/scans.py ia_resolve)."""
    item = iid
    if any(r.get("item") == item and r.get("complete") for r in rows(ITEMS)):
        return
    doc = net.get(f"https://archive.org/metadata/{quote(iid)}", "manifest").json()
    md = doc.get("metadata", {})
    rights = " | ".join(f"{k}={flat(md[k])}" for k in ("licenseurl", "possible-copyright-status", "rights") if md.get(k))
    rights = rights or f"Public Domain per IMSLP page (IMSLP file {','.join(ids)}; IMSLP licence text: {imslp_licence or 'Public Domain'})"
    if doc.get("is_dark") or md.get("access-restricted-item") in ("true", True):
        skip("archive.org", ids, "item is dark or access-restricted", iid)
        return
    n = int(md.get("imagecount") or 0)
    if not n:
        skip("archive.org", ids, "no imagecount", iid)
        return
    from concurrent.futures import ThreadPoolExecutor
    workers = polite.suggested_workers("archive.org")   # threads that fill the allowed rate (host cap 3 req/s in registry/host_caps.tsv), not more
    with ThreadPoolExecutor(workers) as ex:
        total = sum(ex.map(lambda i: store(net, host, item, f"p{i + 1:04d}.jpg", f"https://archive.org/download/{quote(iid)}/page/n{i}_w2000.jpg", "image", ids, rights, done),
                           range(min(n, MAX_PAGES))))
    append(ITEMS, {"t": now(), "host": host, "item": item, "title": flat(md.get("title")), "metadata": {"creator": flat(md.get("creator")), "date": flat(md.get("date")),
                   "mediatype": flat(md.get("mediatype")), "subject": flat(md.get("subject"))}, "imslp_files": ids, "pages_in_manifest": n,
                   "pages_fetched": min(n, MAX_PAGES), "bytes_this_run": total, "complete": True, "rights": rights})


def bsb_item(net, host, query, ids, imslp_licence, done):
    """BSB/MDZ: the IMSLP link is a search for a record number; exactly one hit that is a score with IIIF = the item.
    Rights come from the manifest `license`; only open ones (public domain mark, CC, no copyright) are fetched."""
    from ingest.scans import classify_rights
    r = net.get(f"https://www.digitale-sammlungen.de/api/search?query={quote(query)}&handler=simple-all&pageSize=5&ocrContext=0", "search").json()
    docs = r.get("docs", [])
    if r.get("numTotal") != 1 or docs[0].get("contentType") != "score" or not docs[0].get("iiifAvailable"):
        skip(host, ids, f"search for {query}: numTotal {r.get('numTotal')}, not exactly one IIIF score", query)
        return
    bsb = docs[0]["id"]
    mu = f"https://api.digitale-sammlungen.de/iiif/presentation/v2/{bsb}/manifest"
    m = net.get(mu, "manifest").json()
    rights = flat(m.get("license"))
    if classify_rights(rights) != "open":
        skip(host, ids, f"{bsb}: rights not open: {rights or 'none given'}", mu)
        return
    iiif_item(net, "api.digitale-sammlungen.de", mu, ids, imslp_licence, "full", done, item=bsb)


def contentdm_item(net, host, base, coll, rec, ids, imslp_licence, done):
    """CONTENTdm (Ball State): record fields for rights, compound-object info for the pages, IIIF image per page pointer."""
    rj = net.get(f"{base}/digital/api/singleitem/collection/{coll}/id/{rec}", "manifest").json()
    f = {x["label"]: x.get("value") for x in rj.get("fields", [])}
    rights = " | ".join(f"{k}: {v}" for k, v in f.items() if re.search(r"right|copyright status|licen", k, re.I) and v) or \
        f"Public Domain per IMSLP page (IMSLP file {','.join(ids)}; IMSLP licence text: {imslp_licence or 'Public Domain'})"
    cj = net.get(f"{base}/digital/bl/dmwebservices/index.php?q=dmGetCompoundObjectInfo/{coll}/{rec}/json", "manifest").json()
    pages = [p["pageptr"] for p in cj.get("page", [])] or [rec]
    total = 0
    for n, ptr in enumerate(pages, 1):
        total += store(net, urlsplit(base).netloc, f"{coll}_{rec}", f"p{n:04d}.jpg", f"{base}/digital/iiif/{coll}/{ptr}/full/full/0/default.jpg", "image", ids, rights, done)
    append(ITEMS, {"t": now(), "host": urlsplit(base).netloc, "item": f"{coll}_{rec}", "title": f.get("Title"), "metadata": {k: v for k, v in f.items() if k in ("Composer", "Publisher", "Original Date", "Form/Genre of Music")},
                   "imslp_files": ids, "pages_in_manifest": len(pages), "pages_fetched": len(pages), "bytes_this_run": total, "complete": True, "rights": rights})


def widen_blb(net, done, deadline_epoch):
    """Scope 3: BLB Karlsruhe OAI set Musikalien (the library's own music set, METS via ListRecords, 10 records per answer). Only records whose
    accessCondition is open (PDM 1.0) are fetched; pages through the IIIF image service i3f/v20/<page id> (robots: /i3f/ allowed, /id/ disallowed).
    Resumable: the resumptionToken after the last fully processed answer is kept in _state/blb_oai.json."""
    import xml.etree.ElementTree as ET
    from urllib.parse import urlencode
    from ingest.scans import classify_rights
    host = "digital.blb-karlsruhe.de"
    st_path = OUT / "_state" / "blb_oai.json"
    st_path.parent.mkdir(parents=True, exist_ok=True)
    st = json.loads(st_path.read_text()) if st_path.exists() else {"token": None, "answers": 0, "records": 0, "fetched_items": 0, "skipped_rights": 0, "no_pages": 0}
    already = {m.group(1) for r in rows(ITEMS) for m in [re.search(r"/v20/(\d+)/manifest", r.get("manifest_url") or "")] if m}
    ln = lambda e: e.tag.rsplit("}", 1)[-1]  # noqa: E731
    while time.time() < deadline_epoch:
        q = {"verb": "ListRecords", "resumptionToken": st["token"]} if st["token"] else {"verb": "ListRecords", "metadataPrefix": "mets", "set": "Musikalien"}
        root = ET.fromstring(net.get(f"https://{host}/oai?{urlencode(q)}", "oai").content)
        token = None
        for rec in root.iter():
            if ln(rec) == "resumptionToken" and (rec.text or "").strip():
                token = rec.text.strip()
            if ln(rec) != "record":
                continue
            hdr = next(c for c in rec if ln(c) == "header")
            if hdr.get("status") == "deleted":
                continue
            recid = next(c.text for c in hdr if ln(c) == "identifier").rsplit(":", 1)[-1]
            st["records"] += 1
            if recid in already or any(r.get("item") == f"oai_{recid}" and r.get("complete") for r in rows(ITEMS)):
                continue
            rights = [" ".join(filter(None, [(e.text or "").strip(), e.get("{http://www.w3.org/1999/xlink}href", "")])) for e in rec.iter() if ln(e) == "accessCondition"]
            rights = " | ".join(r for r in rights if r)
            title = next(((e.text or "").strip() for e in rec.iter() if ln(e) == "title"), "")
            grp = next((g for g in rec.iter() if ln(g) == "fileGrp" and g.get("USE") == "DEFAULT"), None)
            pids = [f.get("{http://www.w3.org/1999/xlink}href").rstrip("/").rsplit("/", 1)[-1] for f in (grp if grp is not None else []) for f in f if ln(f) == "FLocat"]
            if classify_rights(rights) != "open":
                st["skipped_rights"] += 1
                skip(host, [], f"record {recid}: rights not open: {rights or 'none given'}", f"oai:{recid}")
                continue
            if not pids:
                st["no_pages"] += 1
                continue
            total = 0
            for n, pid in enumerate(pids[:MAX_PAGES], 1):
                total += store(net, host, f"oai_{recid}", f"p{n:04d}.jpg", f"https://{host}/i3f/v20/{pid}/full/full/0/default.jpg", "image", [], rights, done)
            append(ITEMS, {"t": now(), "host": host, "item": f"oai_{recid}", "title": title, "metadata": {"oai_set": "Musikalien"}, "imslp_files": [],
                           "pages_in_manifest": len(pids), "pages_fetched": min(len(pids), MAX_PAGES), "bytes_this_run": total, "complete": True, "rights": rights,
                           "scope": "widening beyond the 419 IMSLP files (OAI set Musikalien)"})
            st["fetched_items"] += 1
            if time.time() >= deadline_epoch:
                break
        else:
            st.update(token=token, answers=st["answers"] + 1)   # whole answer processed: advance the cursor
            st_path.write_text(json.dumps(st))
            if not token:
                return
            continue
        st_path.write_text(json.dumps(st))   # deadline hit mid-answer: cursor stays, the finished items are skipped on resume
        return


# ---- driver -----------------------------------------------------------------------------------------------------
def manifest_urls_from_notes():
    """T58b wrote the IIIF manifest URL of each file into the state column of library_resolution_b.tsv."""
    out = {}
    for r in csv.DictReader(open(TSV), delimiter="\t"):
        m = re.search(r"https?://\S+manifest/?", r["state"])
        if m:
            out[r["imslp_file"]] = m.group(0)
    return out


def group(links, pred):
    g = {}
    for fid, d in links.items():
        if d["lib_url"] and pred(urlsplit(d["lib_url"]).netloc):
            g.setdefault(fid, d)
    return g


def run_host(name, net, links, done):
    L = lambda hosts: group(links, lambda h: h in hosts)  # noqa: E731
    if name in ("bonn", "karlsruhe", "kassel"):
        host = {"bonn": "digitale-sammlungen.ulb.uni-bonn.de", "karlsruhe": "digital.blb-karlsruhe.de", "kassel": "orka.bibliothek.uni-kassel.de"}[name]
        mans = manifest_urls_from_notes()
        by = {}
        for fid, d in links.items():
            if fid in mans and urlsplit(mans[fid]).netloc == host:
                by.setdefault(mans[fid], []).append(fid)
        for mu, ids in by.items():
            try:
                iiif_item(net, host, mu, ids, links[ids[0]]["licence"], "full", done)
            except (polite.Refused, Exception) as e:  # one item failing must not stop the host; the reason is logged and listed
                skip(host, ids, f"{type(e).__name__}: {e}"[:300], mu)
                if isinstance(e, (polite.HostTripped, ChallengeWall)):
                    return
    elif name == "archive":
        for fid, d in L({"archive.org", "www.archive.org"}).items():
            u = d["lib_url"]
            m = re.search(r"archive\.org/(?:details|stream)/([^/?#]+)", u)
            try:
                ia_item(net, "archive.org", m.group(1), [fid], d["licence"], done)
            except Exception as e:
                skip("archive.org", [fid], f"{type(e).__name__}: {e}"[:300], u)
                if isinstance(e, polite.HostTripped):
                    return
    elif name == "bsb":
        for fid, d in L({"www.digitale-sammlungen.de"}).items():
            q = re.search(r"query=(\d+)", d["lib_url"]).group(1)
            try:
                bsb_item(net, "www.digitale-sammlungen.de", q, [fid], d["licence"], done)
            except Exception as e:
                skip("www.digitale-sammlungen.de", [fid], f"{type(e).__name__}: {e}"[:300], d["lib_url"])
                if isinstance(e, polite.HostTripped):
                    return
    elif name == "widen-blb":
        deadline = time.mktime(time.strptime(os.environ["T46_DEADLINE_UTC"], "%Y-%m-%dT%H:%M:%SZ")) - time.timezone
        try:
            widen_blb(net, done, deadline)
        except Exception as e:
            skip("digital.blb-karlsruhe.de", [], f"widen-blb stopped: {type(e).__name__}: {e}"[:300])
    elif name == "bsu":
        for fid, d in L({"libx.bsu.edu"}).items():
            m = re.search(r"collection/(\w+)/id/(\d+)", d["lib_url"])
            try:
                contentdm_item(net, "dmr.bsu.edu", "https://dmr.bsu.edu", m.group(1), m.group(2), [fid], d["licence"], done)
            except Exception as e:
                skip("libx.bsu.edu", [fid], f"{type(e).__name__}: {e}"[:300], d["lib_url"])


NAMES = ["bonn", "karlsruhe", "kassel", "archive", "bsb", "bsu"]

if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    names = sys.argv[1:] or NAMES
    links, done = load_links(), have_manifest_rows()
    net = Net()
    threads = [threading.Thread(target=run_host, args=(n, net, links, done), name=n) for n in names]   # one thread per host: each host keeps its own pace
    for t in threads:
        t.start()
    for t in threads:
        t.join()
