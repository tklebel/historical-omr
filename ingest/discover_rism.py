"""G3 discovery: which hosts hold digitised scores of a composer, according to RISM (rism.online).

Pages the RISM source search (has-digitization:true) for one composer, fetches every source record, pulls
out the links that point away from RISM, groups them by host and writes one jsonl row per host:
{host, count, examples (<=5 urls), composers}. All requests go through ingest.polite.Polite (allowlist,
robots.txt, 1 req/s per host). A robots.txt refusal is NOT worked around: it stops the run.

usage: python -m ingest.discover_rism <composer> [--out data/discovery/rism_<composer>.jsonl] [--max-pages N]
"""
import argparse
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path
from urllib.parse import quote, urlsplit

from ingest.polite import Polite

PROJECT = Path(__file__).resolve().parent.parent
BASE = os.environ.get("OMR_RISM_BASE", "https://rism.online")
HEADERS = {"Accept": "application/ld+json"}
LINK_KEY = re.compile(r"digit|link|url|iiif|manifest|external|resource", re.I)


def search_url(composer: str) -> str:
    return f"{BASE}/search?mode=sources&q={quote(composer)}&rows=100&fq=has-digitization:true"


def source_ids(client: Polite, composer: str, max_pages: int | None = None):
    """Yield the source record URL of every search hit, following view.next."""
    url, page = search_url(composer), 0
    while url and (max_pages is None or page < max_pages):
        d = client.get(url, headers=HEADERS).json()
        for item in d.get("items", []):
            yield item["id"]
        url = (d.get("view") or {}).get("next")
        page += 1


def external_links(record, own_host: str, under_link_key=False) -> set[str]:
    """http(s) URLs found under link-like keys anywhere in a record, excluding RISM's own host."""
    found = set()
    if isinstance(record, str):
        if under_link_key and record.startswith(("http://", "https://")) and urlsplit(record).netloc != own_host:
            found.add(record)
    elif isinstance(record, dict):
        for k, v in record.items():
            found |= external_links(v, own_host, under_link_key or bool(LINK_KEY.search(k)))
    elif isinstance(record, list):
        for v in record:
            found |= external_links(v, own_host, under_link_key)
    return found


def discover(client: Polite, composer: str, max_pages: int | None = None) -> tuple[list[dict], dict]:
    own = urlsplit(BASE).netloc
    by_host: dict[str, set[str]] = defaultdict(set)
    n_sources = n_with_links = 0
    for sid in source_ids(client, composer, max_pages):
        n_sources += 1
        links = external_links(client.get(sid, headers=HEADERS).json(), own)
        n_with_links += bool(links)
        for u in links:
            by_host[urlsplit(u).netloc].add(u)
    rows = [{"host": h, "count": len(us), "examples": sorted(us)[:5], "composers": [composer]}
            for h, us in sorted(by_host.items(), key=lambda kv: -len(kv[1]))]
    return rows, {"sources": n_sources, "sources_with_external_links": n_with_links, "hosts": len(rows)}


def write_jsonl(rows: list[dict], out: Path):
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f".{out.name}.{os.getpid()}.tmp")
    tmp.write_text("".join(json.dumps(r) + "\n" for r in rows))
    os.replace(tmp, out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("composer")
    ap.add_argument("--out")
    ap.add_argument("--max-pages", type=int)
    a = ap.parse_args()
    out = Path(a.out or PROJECT / "data" / "discovery" / f"rism_{a.composer.lower()}.jsonl")
    rows, counts = discover(Polite(), a.composer, a.max_pages)
    write_jsonl(rows, out)
    print(f"digitised sources: {counts['sources']}; with external links: {counts['sources_with_external_links']}; "
          f"distinct hosts: {counts['hosts']}; wrote {out}", file=sys.stdout)
