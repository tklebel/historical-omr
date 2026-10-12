"""Harvester for unlabelled public-domain sheet-music page images from library OAI-PMH / IIIF / JSON endpoints.

usage: python ingest/scans.py <library_id> canary|bulk [--max-items N]      (library_id = registry/sources/<id>.yaml)

Per library: (1) enumerate item ids into data/scans/<id>/items.jsonl, resumable from data/scans/<id>/state.json;
(2) per item resolve rights + page image urls (OAI METS, IIIF manifest v2/v3, or the library's own API), skip items
whose rights field is not public domain / an open licence (logged with the field verbatim); (3) per page fetch,
greyscale, long side <= 1500 px, JPEG q85, store.put (content addressed), ledger row per page; (4) reserve
pages x 2 MB per item before fetching, stop cleanly when the budget refuses; (5) `canary` runs 20 items and judges
them with ingest/canary.py, `bulk` refuses unless canary.bulk_allowed(<id>, "scans").
Every request goes through polite.Polite. A page is the canary's unit (a book is not an image).
"""
import argparse
import io
import json
import os
import re
import sys
import threading
import time
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import quote, urlencode, urlsplit

import requests
import yaml
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from ingest import budget, canary, polite, store  # noqa: E402

PROJECT = Path(__file__).resolve().parent.parent
STAGE = "scans"                  # the stage name canary.bulk_allowed is asked about
LONG_SIDE, JPEG_Q = 1500, 85
BYTES_PER_PAGE = 2_000_000       # worst-case reservation per page
MAX_PAGES = 400                  # per item; longer items keep their first 400 pages (recorded as truncated)
CANARY_ITEMS = 20


class Skip(Exception):
    def __init__(self, reason, rights=None):
        super().__init__(reason)
        self.reason, self.rights = reason, rights


class BulkRefused(Exception):
    pass


# ---- rights -------------------------------------------------------------------------------------------------------
CLOSED = re.compile(r"copyrighted|(?<!not_)(?<!not )\bin[_ ]copyright|rightsstatements\.org/vocab/inc|all rights reserved|"
                    r"/by-nd|/by-nc-nd|nc-nd|-nd\b|restricted-access|urheberrechtlich gesch|\bprivate\b|\bcnc\b", re.I)
OPEN = re.compile(r"public ?domain|\bpdm\b|\bcc0\b|noc-us|noc-oklr|noc-nc|no copyright|licenses/by(-nc)?(-sa)?/|cc[- ]by(-nc)?(-sa)?\b|"
                  r"kein urheberrecht|gemeinfrei|domaine public|not_in_copyright|\bpolicy:public\b|\baccessibility:public\b|open access", re.I)


def classify_rights(text: str | None) -> str:
    """'open' (public domain, CC0, CC-BY, -SA, -NC: non-commercial research may use NC, DECISIONS 2026-10-11),
    'closed' (in copyright, no-derivatives, restricted) or 'unknown' (nothing to judge). Closed wins over open."""
    if not text or not text.strip():
        return "unknown"
    if CLOSED.search(text):
        return "closed"
    return "open" if OPEN.search(text) else "closed"   # a rights field we do not recognise is not an open licence


# ---- xml / json helpers -------------------------------------------------------------------------------------------
def loc(el) -> str:
    return el.tag.rsplit("}", 1)[-1]


def ok(r, url=""):
    if r.status_code != 200:
        raise ValueError(f"http {r.status_code} for {url[:150]}")
    if r.content[:512].lstrip().lower().startswith((b"<!doctype html", b"<html")):
        raise polite.HostTripped(f"anti-bot challenge page instead of data from {urlsplit(url).netloc}; stopping, nothing more is sent")
    return r


def parse_xml(r) -> ET.Element:
    return ET.fromstring(ok(r, getattr(r, "url", "")).content)


def get_json(http, url: str):
    return ok(http.get(url), url).json()


def flat(v) -> str:
    """IIIF label/value shapes (string, {'@value'}, {'en': [..]}, list) -> one string."""
    if isinstance(v, str):
        return v
    if isinstance(v, list):
        return "; ".join(flat(x) for x in v)
    if isinstance(v, dict):
        return "; ".join(flat(x) for k, x in v.items() if k not in ("@language", "language"))
    return "" if v is None else str(v)


def oai_url(endpoint, **q):
    return endpoint + ("&" if "?" in endpoint else "?") + urlencode(q)


# ---- enumeration pagers: (http, lib, cursor) -> (rows, next_cursor | None) ------------------------------------------
def oai_page(http, lib, cur):
    cur = cur or {"set": 0, "token": None}
    sets = lib.opts.get("sets") or [lib.params.get("set")]
    ep = lib.endpoint
    if cur["token"]:
        url = oai_url(ep, verb="ListIdentifiers", resumptionToken=cur["token"])
    else:
        q = {"verb": "ListIdentifiers", "metadataPrefix": lib.params["metadataPrefix"]}
        if sets[cur["set"]]:
            q["set"] = sets[cur["set"]]
        url = oai_url(ep, **q)
    root = parse_xml(http.get(url))
    rows, token = [], None
    for el in root.iter():
        name = loc(el)
        if name == "error":
            if el.get("code") != "noRecordsMatch":
                raise RuntimeError(f"OAI error {el.get('code')}: {(el.text or '')[:100]} for {url}")
        elif name == "header" and el.get("status") != "deleted":
            rows.append({"id": next(c.text for c in el if loc(c) == "identifier")})
        elif name == "resumptionToken" and (el.text or "").strip():
            token = el.text.strip()
    if token:
        return rows, {"set": cur["set"], "token": token}
    return rows, ({"set": cur["set"] + 1, "token": None} if cur["set"] + 1 < len(sets) else None)


def ia_page(http, lib, cur):
    """archive.org scrape API: cursor paging with no result cap (advancedsearch.php stops at 10,000)."""
    q = {"q": lib.params["q"], "fields": "identifier", "count": 1000, **({"cursor": cur} if cur else {})}
    resp = get_json(http, oai_url(lib.endpoint, **q))
    return [{"id": d["identifier"]} for d in resp["items"]], resp.get("cursor")


def solr_page(http, lib, cur):
    start, rows_per = (cur or 0), 100
    q = dict(lib.params, rows=rows_per, start=start)
    rf = lib.opts.get("rights_field")
    if rf:
        q["fl"] = f"{q['fl']},{rf}"
    resp = get_json(http, oai_url(lib.endpoint, **q))["response"]
    id_field = lib.opts["id_field"]
    rows = []
    for d in resp["docs"]:
        title = d.get("primary_title") or d.get("dc.title")
        row = {"id": d[id_field], "title": flat(title)}
        if d.get("object_type") == "image":
            row["skip"] = "object_type image (cover lithograph or child record; the parent set carries the pages)"
        if rf and d.get(rf):
            row["rights"] = flat(d[rf])
        rows.append(row)
    nxt = start + rows_per
    return rows, (nxt if resp["docs"] and nxt < resp["numFound"] else None)


def nb_page(http, lib, cur):
    r = get_json(http, cur or oai_url(lib.endpoint, **lib.params))
    rows = []
    for it in r["_embedded"]["items"]:
        a = it.get("accessInfo", {})
        rights = f"license={a.get('license')}; isPublicDomain={a.get('isPublicDomain')}; accessAllowedFrom={a.get('accessAllowedFrom')}"
        if a.get("accessAllowedFrom") != "EVERYWHERE":
            rights += "; restricted-access (not open outside Norway)"
        elif a.get("isPublicDomain"):
            rights = "publicdomain; " + rights
        rows.append({"id": it["id"], "rights": rights, "manifest_url": it["_links"]["presentation"]["href"],
                     "title": it.get("metadata", {}).get("title", "")})
    return rows, (r.get("_links", {}).get("next") or {}).get("href")


def commons_page(http, lib, cur):
    cur = cur or {"todo": [lib.params["cmtitle"]], "seen": [lib.params["cmtitle"]], "cont": None}
    cat = cur["todo"][0]
    q = dict(lib.params, cmtitle=cat, cmtype="file|subcat")
    if cur["cont"]:
        q["cmcontinue"] = cur["cont"]
    r = get_json(http, oai_url(lib.endpoint, **q))
    rows = []
    for m in r["query"]["categorymembers"]:
        if m["ns"] == 14 and m["title"] not in cur["seen"]:
            cur["todo"].append(m["title"])
            cur["seen"].append(m["title"])
        elif m["ns"] == 6:
            rows.append({"id": m["title"]})
    cont = r.get("continue", {}).get("cmcontinue")
    if not cont:
        cur["todo"] = cur["todo"][1:]
    cur["cont"] = cont
    return rows, (cur if cur["todo"] else None)


def mdz_page(http, lib, cur):
    """BSB / MDZ search API (the one the MDZ web page itself calls): type_content:"score" is the music filter, scanDate asc keeps
    the order stable while new scans are added at the end. Pages are 0-based; the cursor is the next page number."""
    page = cur or 0
    r = get_json(http, oai_url(lib.endpoint, **lib.params, startPage=page))
    rows = [{"id": d["id"], "title": flat(d.get("title"))} for d in r["docs"]]
    return rows, (page + 1 if r["docs"] and (page + 1) * lib.params["pageSize"] < r["numTotal"] else None)


def kramerius7_page(http, lib, cur):
    """Kramerius v7 Solr search: the row carries the rights fields verbatim (accessibility, licenses), so a non-public item is
    skipped before any page is looked up."""
    start, rows_per = (cur or 0), lib.params["rows"]
    r = get_json(http, oai_url(lib.endpoint, **lib.params, start=start))["response"]
    rows = [{"id": d["pid"], "title": flat(d.get("title.search")),
             "rights": f"accessibility:{d.get('accessibility')}; licenses:{','.join(d.get('licenses') or [])}"} for d in r["docs"]]
    nxt = start + rows_per
    return rows, (nxt if r["docs"] and nxt < r["numFound"] else None)


PAGERS = {"oai": oai_page, "ia": ia_page, "solr": solr_page, "nb": nb_page, "commons": commons_page,
          "mdz": mdz_page, "kramerius7": kramerius7_page}


# ---- item resolvers: (http, lib, row) -> {"rights", "manifest_url", "pages": [url]} ---------------------------------
def mets_resolve(http, lib, row):
    url = oai_url(lib.endpoint, verb="GetRecord", metadataPrefix=lib.params["metadataPrefix"], identifier=row["id"])
    root = parse_xml(http.get(url))
    for el in root.iter():
        if loc(el) == "error":
            raise RuntimeError(f"OAI error {el.get('code')}: {(el.text or '')[:100]}")
    rights = []
    for el in root.iter():
        if loc(el) == "accessCondition":
            rights.append(" ".join(filter(None, [(el.text or "").strip(), el.get("{http://www.w3.org/1999/xlink}href", "")] +
                                          [(c.text or "").strip() for c in el.iter() if c is not el and (c.text or "").strip()])))
        elif loc(el) == "license" and (el.text or "").strip():
            rights.append(el.text.strip())
    groups = {g.get("USE"): g for g in root.iter() if loc(g) == "fileGrp"}
    grp = next((groups[u] for u in ("MAX", "DEFAULT") if u in groups), None)
    pages = [loc_el.get("{http://www.w3.org/1999/xlink}href") for f in (grp if grp is not None else [])
             if (f.get("MIMETYPE") or "").startswith("image/") for loc_el in f if loc(loc_el) == "FLocat"]
    return {"rights": " | ".join(r for r in rights if r) or None, "manifest_url": url, "pages": pages}


def iiif_pages(m: dict, quality: str = "default") -> list[str]:
    out = []
    if "sequences" in m:  # presentation v2
        for cv in m["sequences"][0]["canvases"]:
            res = cv["images"][0]["resource"]
            svc = res.get("service")
            svc = svc[0] if isinstance(svc, list) else svc
            out.append(f"{(svc['@id'] if '@id' in svc else svc['id']).rstrip('/')}/full/!{LONG_SIDE},{LONG_SIDE}/0/{quality}.jpg" if svc else res["@id"])
    else:                 # presentation v3
        for cv in m["items"]:
            body = cv["items"][0]["items"][0]["body"]
            svc = body.get("service")
            svc = svc[0] if isinstance(svc, list) and svc else None
            out.append(f"{(svc.get('id') or svc['@id']).rstrip('/')}/full/!{LONG_SIDE},{LONG_SIDE}/0/{quality}.jpg" if svc else body["id"])
    return out


def iiif_resolve(http, lib, row):
    url = row.get("manifest_url") or lib.opts["manifest"].format(id=row["id"])
    m = get_json(http, url)
    rights = [flat(m.get(k)) for k in ("rights", "license") if m.get(k)]
    for e in m.get("metadata", []):
        if re.search(r"right|licen|copyright|nutzung|access", flat(e.get("label")), re.I):
            rights.append(f"{flat(e.get('label'))}: {flat(e.get('value'))}")
    return {"rights": " | ".join(rights) or None, "manifest_url": url, "pages": iiif_pages(m, lib.opts.get("quality", "default"))}


def ia_resolve(http, lib, row):
    url = f"https://archive.org/metadata/{quote(row['id'])}"
    doc = get_json(http, url)
    md, formats = doc.get("metadata", {}), {f.get("format") for f in doc.get("files", [])}
    rights = " | ".join(f"{k}={flat(md[k])}" for k in ("licenseurl", "possible-copyright-status", "rights") if md.get(k))
    if doc.get("is_dark") or md.get("access-restricted-item") in ("true", True):
        raise Skip("item is dark or access-restricted", rights or None)
    n = int(md.get("imagecount") or 0)
    if not n and "Single Page Processed JP2 ZIP" not in formats:
        raise Skip("no page-image derivative (no imagecount, no page JP2 zip)", rights or None)
    # the IIIF host is refused by its robots.txt; BookReader pages are served from archive.org (redirect to node hosts).
    # Without an imagecount the page count is unknown: pages are asked for in order until the server errors or repeats a page.
    return {"rights": rights or None, "manifest_url": url, "open_ended": not n,
            "pages": [f"https://archive.org/download/{quote(row['id'])}/page/n{i}_w{LONG_SIDE}.jpg" for i in range(n or MAX_PAGES)]}


def oregon_resolve(http, lib, row):
    url = oai_url(lib.endpoint, verb="GetRecord", metadataPrefix="oai_dc", identifier=row["id"])
    root = parse_xml(http.get(url))
    ids = [(el.text or "").strip() for el in root.iter() if loc(el) == "identifier" and (el.text or "").strip().startswith("http")]
    iiif = next((i for i in ids if "iiif.oregondigital.org" in i and "-jp2-" in i), None)
    if not iiif:
        raise Skip("no IIIF image url in dc:identifier")
    base = re.sub(r"-jp2-\d+\.jp2.*$", "", iiif)
    rights = " | ".join(f"{loc(el)}: {(el.text or '').strip()}" for el in root.iter() if loc(el) in ("rights", "license") and (el.text or "").strip())
    return {"rights": rights or None, "manifest_url": url, "open_ended": True,
            "pages": [f"{base}-jp2-{i:04d}.jp2/full/!{LONG_SIDE},{LONG_SIDE}/0/default.jpg" for i in range(MAX_PAGES)]}


def kramerius_resolve(http, lib, row):
    api = lib.opts["api"]
    item = get_json(http, f"{api}/item/{row['id']}")
    rights = f"policy:{item.get('policy')}"
    if item.get("policy") != "public":
        raise Skip("kramerius policy is not public", rights)
    kids = get_json(http, f"{api}/item/{row['id']}/children")
    return {"rights": rights, "manifest_url": f"{api}/item/{row['id']}/children",
            "pages": [f"{api}/item/{k['pid']}/streams/IMG_FULL" for k in kids if k.get("model") == "page"]}


def kramerius7_resolve(http, lib, row):
    """Pages of one item: its public children of model page, in order; each image is the library's IIIF image at 1500 px."""
    q = {"q": f'own_parent.pid:"{row["id"]}" AND model:page', "fl": "pid,accessibility", "rows": MAX_PAGES + 1,
         "sort": "rels_ext_index.sort asc"}
    url = oai_url(lib.endpoint, **q)
    docs = get_json(http, url)["response"]["docs"]
    return {"rights": row.get("rights"), "manifest_url": url,
            "pages": [f"{lib.opts['iiif']}/{d['pid']}/full/!{LONG_SIDE},{LONG_SIDE}/0/default.jpg" for d in docs if d.get("accessibility") == "public"]}


def commons_resolve(http, lib, row):
    q = {"action": "query", "titles": row["id"], "prop": "imageinfo", "iiprop": "url|mime|extmetadata",
         "iiurlwidth": LONG_SIDE, "format": "json"}
    url = oai_url(lib.endpoint, **q)
    page = next(iter(get_json(http, url)["query"]["pages"].values()))
    ii = (page.get("imageinfo") or [None])[0]
    if not ii:
        raise Skip("no imageinfo")
    ext = ii.get("extmetadata", {})
    val = lambda k: (ext.get(k) or {}).get("value", "")  # noqa: E731
    rights = f"{val('LicenseShortName')}; UsageTerms={val('UsageTerms')}; Copyrighted={val('Copyrighted')}"
    if not ii["mime"].startswith("image/"):
        raise Skip(f"{ii['mime']} needs a page render, not fetched", rights)
    return {"rights": rights, "manifest_url": url, "pages": [ii.get("thumburl") or ii["url"]]}


RESOLVERS = {"mets": mets_resolve, "iiif": iiif_resolve, "ia": ia_resolve, "oregon": oregon_resolve,
             "kramerius": kramerius_resolve, "kramerius7": kramerius7_resolve, "commons": commons_resolve}

# how each registry row is handled (the yaml gives endpoint and params; this says which pager / resolver reads them)
RECIPES = {
    "internet_archive": dict(pager="ia", resolver="ia", unknown_ok=False),
    "slub-oai": dict(pager="oai", resolver="mets"),
    "blb-karlsruhe": dict(pager="oai", resolver="mets"),
    "muenster": dict(pager="oai", resolver="mets", sets=["mromberg", "fuerstenau", "mnordkirchen"]),
    "dilibri": dict(pager="oai", resolver="mets"),
    "frankfurt": dict(pager="oai", resolver="mets"),
    "oregon-digital-sheetmusic": dict(pager="oai", resolver="oregon"),
    "brown-bdr-sheetmusic": dict(pager="solr", resolver="iiif", id_field="pid", rights_field="mods_access_condition_rights_text_tsim",
                                 manifest="https://repository.library.brown.edu/iiif/presentation/{id}/manifest.json"),
    "nb-noter": dict(pager="nb", resolver="iiif"),
    "nkp-kramerius": dict(pager="solr", resolver="kramerius", id_field="PID", api="https://kramerius5.nkp.cz/search/api/v5.0"),
    "commons-sheet-music": dict(pager="commons", resolver="commons"),
    "bsb_mdz": dict(pager="mdz", resolver="iiif", quality="gray", manifest="https://api.digitale-sammlungen.de/iiif/presentation/v2/{id}/manifest"),
    "mzk-kramerius": dict(pager="kramerius7", resolver="kramerius7", unknown_ok=False, iiif="https://api.kramerius.mzk.cz/search/iiif"),
}


class Lib:
    def __init__(self, library_id: str, registry: Path = PROJECT / "registry" / "sources"):
        if library_id not in RECIPES:
            raise SystemExit(f"no scan recipe for {library_id!r}; known: {', '.join(sorted(RECIPES))}")
        row = yaml.safe_load((registry / f"{library_id}.yaml").read_text())
        self.id = library_id
        self.endpoint, self.params = row["enumerate"]["endpoint"], dict(row["enumerate"]["params"])
        self.opts = dict(RECIPES[library_id])
        self.unknown_ok = self.opts.pop("unknown_ok", True)
        self.pager, self.resolver = PAGERS[self.opts.pop("pager")], RESOLVERS[self.opts.pop("resolver")]
        self.dir = store.ROOT / "scans" / library_id
        self.walls = 0   # consecutive anti-bot challenge answers


# ---- step 1: enumerate --------------------------------------------------------------------------------------------
def _atomic_json(path: Path, obj):
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(obj))
    os.replace(tmp, path)


def read_items(lib: Lib) -> list[dict]:
    p = lib.dir / "items.jsonl"
    rows = {}
    for line in (p.read_text().splitlines() if p.exists() else []):
        try:
            r = json.loads(line)
        except ValueError:
            continue   # torn last line of a crashed writer: the page it belonged to is fetched again (state was not advanced)
        rows.setdefault(r["id"], r)
    return list(rows.values())


def enumerate_items(http, lib: Lib, limit: int | None = None) -> int:
    """Append item rows page by page; the cursor is saved after each page, so a re-run continues where it stopped.
    Stops once `limit` items are on disk. Returns the number of items on disk."""
    lib.dir.mkdir(parents=True, exist_ok=True)
    state_p, items_p = lib.dir / "state.json", lib.dir / "items.jsonl"
    state = json.loads(state_p.read_text()) if state_p.exists() else {"cursor": None, "complete": False}
    have = {r["id"] for r in read_items(lib)}
    while not state["complete"] and (limit is None or len(have) < limit):
        rows, nxt = lib.pager(http, lib, state["cursor"])
        fresh = [r for r in rows if r["id"] not in have]
        with open(items_p, "a") as f:
            for r in fresh:
                f.write(json.dumps(r) + "\n")
            f.flush()
            os.fsync(f.fileno())
        have |= {r["id"] for r in fresh}
        state = {"cursor": nxt, "complete": nxt is None}
        _atomic_json(state_p, state)
    return len(have)


# ---- steps 2-4: items and pages -----------------------------------------------------------------------------------
def to_jpeg(raw: bytes) -> bytes:
    with Image.open(io.BytesIO(raw)) as im:
        im.load()
        im = im.convert("L")
        scale = LONG_SIDE / max(im.size)
        if scale < 1:
            im = im.resize((max(1, round(im.width * scale)), max(1, round(im.height * scale))), Image.LANCZOS)
        out = io.BytesIO()
        im.save(out, "JPEG", quality=JPEG_Q)
        return out.getvalue()


def fetch_page(http, url: str) -> bytes:
    r = http.get(url)
    if r.status_code == 400 and b"upscaling" in r.content and "/full/!" in url:
        # IIIF 3 forbids !w,h from upscaling: a page under 1500 px is asked for at its own size (MZK, 2026-10-12)
        return fetch_page(http, re.sub(r"/full/!\d+,\d+/", "/full/max/", url))
    if r.status_code != 200:
        raise PageError(f"http {r.status_code}", r.status_code)
    head = r.content[:512].lstrip().lower()
    if "html" in r.headers.get("Content-Type", "").lower() or head.startswith((b"<!doctype html", b"<html")):
        raise PageError("html page instead of an image (anti-bot challenge?)", WALL)
    cl = r.headers.get("Content-Length")
    if cl and not r.headers.get("Content-Encoding") and int(cl) != len(r.content):
        raise PageError(f"truncated: {len(r.content)} of {cl} bytes")
    return r.content


WALL = "wall"   # PageError.status for an html answer where an image was asked for
WALL_STOP_AFTER = 3  # consecutive such answers end the run: we never work our way through a challenge page


class PageError(Exception):
    def __init__(self, msg, status=None):
        super().__init__(msg)
        self.status = status


def process_item(http, lib: Lib, row: dict, items_l: store.Ledger, pages_l: store.Ledger) -> str:
    iid = row["id"]
    if row.get("skip"):
        items_l.record(iid, "skipped", row["skip"], library=lib.id)
        return "skipped"
    hint = row.get("rights")
    if hint and classify_rights(hint) == "closed":
        items_l.record(iid, "skipped", "rights not open", library=lib.id, rights=hint)
        return "skipped"
    try:
        info = lib.resolver(http, lib, row)
    except Skip as s:
        items_l.record(iid, "skipped", s.reason, library=lib.id, rights=s.rights)
        return "skipped"
    except polite.HostTripped:
        raise
    except (ET.ParseError, requests.RequestException, polite.Refused, ValueError, KeyError, RuntimeError) as e:
        items_l.record(iid, "failed", f"resolve: {type(e).__name__}: {e}"[:300], library=lib.id)
        return "failed"
    rights = info.get("rights") or hint
    verdict = classify_rights(rights)
    if verdict == "closed" or (verdict == "unknown" and not lib.unknown_ok):
        items_l.record(iid, "skipped", "rights not open" if verdict == "closed" else "rights field missing (library is mixed-licence)",
                       library=lib.id, rights=rights)
        return "skipped"
    if verdict == "unknown":
        rights = "rights unknown"
    pages = info["pages"][:MAX_PAGES]
    if not pages:
        items_l.record(iid, "skipped", "no page images", library=lib.id, rights=rights)
        return "skipped"
    rid = budget.reserve(f"scans:{lib.id}:{iid}", len(pages) * BYTES_PER_PAGE, root=budget.DATA.parent)  # BudgetRefused ends the run
    try:
        latest = pages_l.latest()
        done = {k for k, r in latest.items() if r["status"] == "done"}
        seen = {r["sha"] for k, r in latest.items() if r["status"] == "done" and k.startswith(f"{iid}#")}   # for open-ended items
        n_ok, n_bad = 0, 0
        for idx, url in enumerate(pages):
            key = f"{iid}#{idx:04d}"
            if key in done:
                n_ok += 1
                continue
            rec = dict(library=lib.id, item_id=iid, page_index=idx, manifest_url=info["manifest_url"], image_url=url, rights=rights)
            t0 = time.perf_counter()
            try:
                raw = fetch_page(http, url)
            except PageError as e:
                if e.status == WALL:
                    lib.walls += 1
                    pages_l.record(key, "failed", str(e), **rec, seconds=time.perf_counter() - t0)
                    if lib.walls >= WALL_STOP_AFTER:
                        raise polite.HostTripped(f"{WALL_STOP_AFTER} anti-bot challenge pages in a row from {urlsplit(url).netloc}; stopping, nothing more is sent")
                    n_bad += 1
                    continue
                if info.get("open_ended") and isinstance(e.status, int) and e.status != 200 and idx > 0:   # first error after page 0 ends the item
                    break   # past the last page of an item whose page count the library does not state
                pages_l.record(key, "failed", str(e), **rec, seconds=time.perf_counter() - t0)
                n_bad += 1
                continue
            except (requests.RequestException, polite.Refused) as e:
                if isinstance(e, polite.HostTripped):
                    raise
                pages_l.record(key, "failed", f"{type(e).__name__}: {e}"[:300], **rec, seconds=time.perf_counter() - t0)
                n_bad += 1
                continue
            try:
                jpeg = to_jpeg(raw)
            except Exception as e:  # PIL raises many types for corrupt data; all mean "does not decode"
                try:
                    store.put(raw, dict(rec, decode_error=f"{type(e).__name__}: {e}"[:200]), expected_kind="undecodable")
                except store.Rejected:
                    pass   # put() quarantined it (expected_kind can never match); recorded as failed below
                pages_l.record(key, "failed", f"does not decode: {type(e).__name__}", **rec, seconds=time.perf_counter() - t0)
                n_bad += 1
                continue
            sha = store.put(jpeg, rec, expected_kind="jpeg")
            if info.get("open_ended") and sha in seen:
                break   # past the last page the server repeats earlier pages (archive.org answers 200 with page 0 again)
            seen.add(sha)
            pages_l.record(key, "done", **rec, sha=sha, bytes=len(jpeg), seconds=time.perf_counter() - t0)
            lib.walls = 0
            n_ok += 1
    finally:
        budget.release(rid)
    ok_all = n_ok > 0 and n_bad == 0   # a partly stored item is "failed" so a re-run fetches just its missing pages
    items_l.record(iid, "done" if ok_all else "failed", "" if ok_all else f"{n_bad} of {n_ok + n_bad} pages not stored" if n_ok else "no page could be stored",
                   library=lib.id, rights=rights, pages=n_ok, pages_listed=len(info["pages"]), truncated=len(info["pages"]) > MAX_PAGES)
    return "done" if ok_all else "failed"


def finished_items(latest: dict) -> set:
    """Items not to touch again: done, or skipped. A skip for rights is final only while the current rule still
    calls those rights closed, so a rule change (NC made usable, 2026-10-11) re-judges the items it skipped."""
    return {i for i, r in latest.items() if r["status"] == "done" or (r["status"] == "skipped" and not (
            r.get("error") == "rights not open" and classify_rights(r.get("rights")) == "open"))}


def run(http, lib: Lib, rows: list[dict]) -> dict:
    """Process items not yet finished. Returns counts plus `stopped` (None, or why the run ended early)."""
    items_l, pages_l = store.Ledger(f"scans_items_{lib.id}"), store.Ledger(f"scans_pages_{lib.id}")
    finished = finished_items(items_l.latest())
    counts, stopped = {"done": 0, "skipped": 0, "failed": 0}, None
    for row in rows:
        if row["id"] in finished:
            continue
        try:
            counts[process_item(http, lib, row, items_l, pages_l)] += 1
        except budget.BudgetRefused as e:
            stopped = f"budget refused: {e}"
            break
        except polite.HostTripped as e:
            stopped = f"host tripped: {e}"
            break
    return {**counts, "stopped": stopped}


def summarise(lib: Lib, rows: list[dict]) -> dict:
    ids = {r["id"] for r in rows}
    items_l, pages_l = store.Ledger(f"scans_items_{lib.id}"), store.Ledger(f"scans_pages_{lib.id}")
    il = {i: r for i, r in items_l.latest().items() if i in ids}
    reasons: dict[str, int] = {}
    for r in il.values():
        if r["status"] != "done":
            k = f"{r['status']}: {r['error'][:80]}"
            reasons[k] = reasons.get(k, 0) + 1
    unknown = sum(1 for r in il.values() if r["status"] == "done" and r.get("rights") == "rights unknown")
    pages = {k: r for k, r in pages_l.latest().items() if k.split("#")[0] in ids}
    stored = [r for r in pages.values() if r["status"] == "done"]
    return {"items_considered": len(il), "items_kept": sum(1 for r in il.values() if r["status"] == "done"),
            "kept_with_rights_unknown": unknown, "not_kept_reasons": reasons,
            "pages_stored": len(stored), "pages_failed": len(pages) - len(stored), "bytes": sum(r["bytes"] for r in stored)}


# ---- step 5: canary and bulk --------------------------------------------------------------------------------------
def run_canary(http, lib: Lib, n_items: int = CANARY_ITEMS) -> dict:
    enumerate_items(http, lib, limit=n_items)
    rows = read_items(lib)[:n_items]
    result = run(http, lib, rows)
    if result["stopped"]:   # a run that ended early is not a canary: do not judge (or write a verdict for) a part-finished set
        return {"run": result, "summary": summarise(lib, rows), "verdict": None}
    pages_l = store.Ledger(f"scans_pages_{lib.id}")
    ids = {r["id"] for r in rows}
    meta = {k: {} for k in pages_l.latest() if k.split("#")[0] in ids}
    verdict = canary.judge_measured(lib.id, STAGE, canary.measure_from_ledger(pages_l, meta))
    return {"run": result, "summary": summarise(lib, rows), "verdict": verdict}


def run_bulk(http, lib: Lib, max_items: int | None = None) -> dict:
    if not canary.bulk_allowed(lib.id, STAGE):
        raise BulkRefused(f"{lib.id}: no passing canary for stage {STAGE!r} under the current gate; run `canary` first")
    enumerate_items(http, lib, limit=max_items)
    rows = read_items(lib)[:max_items]
    return {"run": run(http, lib, rows), "summary": summarise(lib, rows)}


STALL_S = 1800    # a bulk run whose ledgers have not grown for this long has hung (BSB 2026-10-12: 50 min on a closed socket)
STALL_EXIT = 75   # the unit restarts on this code only (RestartForceExitStatus=75); a wall or refusal still ends the run


def stalled(ledgers: list[Path], now: float, stall_s: float = STALL_S) -> bool:
    """True when none of the ledger files has been written for stall_s seconds (a missing file counts as not written)."""
    return now - max((p.stat().st_mtime for p in ledgers if p.exists()), default=0) > stall_s


def watch_for_stall(lib: Lib, stall_s: float = STALL_S, every_s: float = 60):
    ledgers = [store.Ledger(f"scans_items_{lib.id}").path, store.Ledger(f"scans_pages_{lib.id}").path]
    start = time.time()

    def loop():
        while True:
            time.sleep(every_s)
            if time.time() - start > stall_s and stalled(ledgers, time.time(), stall_s):
                print(f"STALLED: no ledger write for {stall_s:.0f} s; exiting {STALL_EXIT} so the unit restarts", file=sys.stderr, flush=True)
                os._exit(STALL_EXIT)
    threading.Thread(target=loop, daemon=True).start()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("library")
    ap.add_argument("mode", choices=["canary", "bulk"])
    ap.add_argument("--max-items", type=int)
    a = ap.parse_args()
    if ".claude/worktrees" in str(store.ROOT) and not os.environ.get("OMR_DATA"):
        sys.exit("refusing: data/ here is a worktree copy; set OMR_DATA to the main project's data/")
    lib, http = Lib(a.library), polite.Polite()
    if a.mode == "bulk":
        watch_for_stall(lib)
    try:
        out = run_canary(http, lib, a.max_items or CANARY_ITEMS) if a.mode == "canary" else run_bulk(http, lib, a.max_items)
    except BulkRefused as e:
        sys.exit(f"refused: {e}")
    except polite.Refused as e:
        sys.exit(f"stopped: {e}")
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
