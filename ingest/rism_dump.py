"""Discovery from RISM's monthly open-data export (rism.digital/exports, CC-BY 3.0): which hosts hold digitised
copies of music sources, according to the MARC 856 links of every RISM source record.

This replaces querying rism.online/search, which its robots.txt disallows ("Disallow: /search?", checked
2026-10-10). The export is one file; it is fetched through Polite (allowlist, robots, 1 req/s), with a budget
reservation, and checked against the sha1 RISM publishes in files.json before it is used. The reservation is the
response's Content-Length (DEFAULT_RESERVE when none is sent), and the download stops before writing past it.

usage: python -m ingest.rism_dump fetch            # download source-latest.xml.gz, verify sha1
       python -m ingest.rism_dump hosts <dump.gz>  # -> data/discovery/rism_dump_hosts.jsonl
"""
import gzip
import hashlib
import json
import os
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import urlsplit
from xml.etree.ElementTree import iterparse

from ingest import budget
from ingest.polite import Polite

PROJECT = Path(__file__).resolve().parent.parent
DATA = Path(os.environ.get("OMR_DATA", PROJECT / "data"))
EXPORTS = "https://rism.digital/exports/"
MARC = "{http://www.loc.gov/MARC21/slim}"
DEFAULT_RESERVE = 700 * 2**20   # source-2026-10-01.xml.gz was 567,857,548 bytes


def fetch(name: str = "source-latest.xml.gz") -> Path:
    client = Polite()
    entry = next(e for e in client.get(EXPORTS + "files.json").json() if e["filename"] == name)
    out = DATA / "raw" / "rism" / f"{name.replace('-latest', '-' + entry['modified_date'])}"
    if out.exists():
        return out
    out.parent.mkdir(parents=True, exist_ok=True)
    r = client.get(EXPORTS + name, stream=True)
    r.raise_for_status()
    reserved = int(r.headers.get("Content-Length") or DEFAULT_RESERVE)
    rid = budget.reserve(f"rism_dump {name}", reserved)
    try:
        tmp, h, written = out.with_name(f".{out.name}.{os.getpid()}.tmp"), hashlib.sha1(), 0
        with open(tmp, "wb") as f:
            for chunk in r.iter_content(1 << 20):
                written += len(chunk)
                if written > reserved:
                    break
                f.write(chunk)
                h.update(chunk)
        if written > reserved:
            tmp.unlink()
            raise RuntimeError(f"{name}: download ran past its reservation of {reserved} bytes; stopped")
        if h.hexdigest() != entry["sha1"]:
            tmp.unlink()
            raise RuntimeError(f"{name}: sha1 {h.hexdigest()} != published {entry['sha1']}")
        os.replace(tmp, out)
    finally:
        r.close()
        budget.release(rid)
    return out


def hosts(dump: Path) -> tuple[list[dict], dict]:
    """One row per host linked from an 856$u: number of RISM sources linking there, up to 5 example URLs."""
    sources_by_host: dict[str, set[str]] = defaultdict(set)
    examples: dict[str, list[str]] = defaultdict(list)
    n_records = n_with_links = 0
    with gzip.open(dump) as f:
        for _, el in iterparse(f):
            if el.tag != MARC + "record":
                continue
            n_records += 1
            rid = next((c.text for c in el.iter(MARC + "controlfield") if c.get("tag") == "001"), None)
            urls = [sf.text for df in el.iter(MARC + "datafield") if df.get("tag") == "856"
                    for sf in df.iter(MARC + "subfield") if sf.get("code") == "u" and sf.text]
            n_with_links += bool(urls)
            for u in urls:
                h = urlsplit(u.strip()).netloc.lower()
                if h:
                    sources_by_host[h].add(rid)
                    if len(examples[h]) < 5:
                        examples[h].append(u.strip())
            el.clear()
    rows = [{"host": h, "sources": len(s), "examples": examples[h]}
            for h, s in sorted(sources_by_host.items(), key=lambda kv: -len(kv[1]))]
    return rows, {"records": n_records, "records_with_856": n_with_links, "hosts": len(rows)}


if __name__ == "__main__":
    if sys.argv[1] == "fetch":
        print(fetch())
    else:
        rows, counts = hosts(Path(sys.argv[2]))
        out = DATA / "discovery" / "rism_dump_hosts.jsonl"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text("".join(json.dumps(r) + "\n" for r in rows))
        print(json.dumps(counts), out)
