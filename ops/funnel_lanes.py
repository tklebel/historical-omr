"""Two lanes per funnel source (D-2026-11-15-g, T138/T189): cc_lane (none / counted / sampled / downloaded) and live_lane (not tried / robots-blocked /
crawled at rate X / blocked by site), each with a reason when a lane is not used. Reads data/sweep/funnel.tsv, data/polite/probe_log.jsonl and the polite state
files; writes data/sweep/funnel_lanes.tsv (the funnel ledger has many writers, so the lanes are a joined file keyed by funnel id) and lane counts for FUNNEL_COMPLETENESS.json.
usage: .venv/bin/python ops/funnel_lanes.py"""
import collections, csv, json
from pathlib import Path
from urllib.parse import urlparse

R = Path(__file__).resolve().parent.parent
WALLED = ["cpdl.org", "gallica.bnf.fr", "hymnary.org", "cudl.lib.cam.ac.uk", "nli.org.il", "bndigital.bn.gov.br", "musopen.org"]


def host_stats():
    H = collections.defaultdict(collections.Counter)
    for l in open(R / "data/polite/probe_log.jsonl"):
        r = json.loads(l)
        h = r.get("host") or (urlparse(r["url"]).netloc if str(r.get("url", "")).startswith("http") else None)
        if not h:
            continue
        if r.get("refused"):
            H[h]["robots" if "robots.txt disallows" in str(r["refused"]) else "tripped"] += 1
        else:
            H[h][str(r.get("status"))] += 1
    return H


def state(host):
    p = R / "data/polite" / f"{host}.json"
    return json.loads(p.read_text()) if p.exists() else {}


def lanes(host, H):
    v, st = H.get(host, collections.Counter()), state(host)
    n200 = v.get("200", 0)
    blocked = sum(v.get(k, 0) for k in ("403", "429")) + (1 if st.get("tripped") else 0)
    if st.get("tripped"):
        live = ("blocked by site", f"breaker tripped {st.get('tripped_at', '')} after 403/429/503 answers; {n200} pages answered 200 before; walled hosts are not reset by us")
    elif not v and not st:
        live = ("not tried", "no request logged for this host; the source is not downloaded yet or was reached through another host name")
    elif n200:
        extra = f"; {v.get('robots', 0)} robots refusals, {blocked} blocks" if (v.get("robots") or blocked) else ""
        live = (f"crawled at rate {st.get('rate', 'n/a')} req/s ({n200} pages answered 200{extra})", "")
    elif v.get("robots"):
        live = ("robots-blocked", f"{v['robots']} logged robots.txt refusals, no 200 page")
    elif blocked:
        live = ("blocked by site", f"{blocked} 403/429 answers or breaker tripped ({st.get('tripped_at', '')}), no 200 page")
    else:
        live = ("not tried", f"{sum(v.values())} logged requests, none answered 200 ({dict(v)})")
    if host in WALLED:
        cc = ("sampled", "CDX index counts per crawl (data/enumerations/cc_cdx_pages) and bulk index sample (data/enumerations/cc_walled); no WARC page downloaded")
    else:
        if st.get("tripped"):
            cc = ("none", "live lane blocked by site, but the host is not one of the 7 walled hosts whose Common Crawl index we count and sample: candidate for the CC lane, not done")
        elif n200:
            cc = ("none", "not needed: the live lane reaches this host")
        else:
            cc = ("none", "host not walled; Common Crawl not used, live lane not yet successful")
    return live, cc


if __name__ == "__main__":
    H = host_stats()
    rows = list(csv.DictReader(open(R / "data/sweep/funnel.tsv"), delimiter="\t"))
    out = []
    for r in rows:
        host = urlparse(r["url"]).netloc
        (ll, lr), (cl, cr) = lanes(host, H)
        out.append({"id": r["id"], "host": host, "state": r["state"], "cc_lane": cl, "cc_lane_reason": cr, "live_lane": ll, "live_lane_reason": lr})
    tmp = R / "data/sweep/funnel_lanes.tsv.tmp"
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0]), delimiter="\t", lineterminator="\n")
        w.writeheader(); w.writerows(out)
    tmp.replace(R / "data/sweep/funnel_lanes.tsv")
    cat = {}   # catalogues: name -> host from the three catalogue grids' cell files
    for g in ("catalogue-enum-1111", "catalogue-list-1112", "catalogue-complete-1113"):
        p = R / "data/sweep" / g / "cells.tsv"
        if p.exists():
            for c in csv.DictReader(open(p), delimiter="\t"):
                u = c.get("base_url") or c.get("list_url") or c.get("url") or ""
                if u.startswith("http"):
                    cat[c.get("name", c["id"])] = urlparse(u).netloc
    walled_live = {}
    cats = []
    for name, host in sorted(cat.items()):
        (ll, lr), (cl, cr) = lanes(host.replace("www.", "") if host.replace("www.", "") in WALLED else host, H)
        cats.append({"catalogue": name, "host": host, "cc_lane": cl, "live_lane": ll})
    for h in WALLED:
        (ll, lr), (cl, cr) = lanes(h, H)
        walled_live[h] = {"live_lane": ll, "live_reason": lr, "cc_lane": cl}
    json.dump({"walled_hosts": walled_live, "catalogues": len(cats), "catalogue_cc_lane": dict(collections.Counter(c["cc_lane"] for c in cats)),
               "catalogue_live_lane": dict(collections.Counter(c["live_lane"].split(" at rate")[0].split(" (")[0] for c in cats))}, open(R / "data/sweep/funnel_lanes_summary.json", "w"), indent=1)
    short = lambda s: s.split(" at rate")[0].split(" (")[0]
    print(json.dumps({"rows": len(out), "cc_lane": dict(collections.Counter(o["cc_lane"] for o in out)), "live_lane": dict(collections.Counter(short(o["live_lane"]) for o in out)),
                      "rows_without_reason_when_lane_unused": sum(1 for o in out if (o["cc_lane"] == "none" and not o["cc_lane_reason"]) or (o["live_lane"].startswith(("not tried", "robots", "blocked")) and not o["live_lane_reason"]))}))
