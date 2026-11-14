"""Per-host delivered rate over the last 24 h from data/polite/probe_log.jsonl -> data/ops/host_rates.tsv (atomic).
Columns: host, requests, req_per_s_24h, req_per_s_busy (first to last request), downloads, bytes, bytes_per_s, allowed_req_per_s, pct_of_allowed_busy.
allowed = 1/Crawl-delay if the polite state shows one, else the configured rate in data/polite/<host>.json (default 1; 5 on big hosts).
usage: python ops/host_rates.py [--hours 24]"""
import argparse, collections, datetime, json, os, re, tempfile, time
from pathlib import Path

R = Path(__file__).resolve().parent.parent
P = R / "data/polite"
ap = argparse.ArgumentParser(); ap.add_argument("--hours", type=float, default=24); a = ap.parse_args()
now, win = time.time(), a.hours * 3600
big = {l.split("#")[0].strip() for l in (R / "registry/big_hosts.txt").read_text().splitlines()}
n, first, last = collections.Counter(), {}, {}
dl, nb, secs = collections.Counter(), collections.Counter(), collections.Counter()
for l in open(P / "probe_log.jsonl"):
    try:
        r = json.loads(l)
        t = datetime.datetime.strptime(r["t"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=datetime.timezone.utc).timestamp()
    except (ValueError, KeyError):
        continue
    if now - t > win:
        continue
    h = r.get("host") or r["url"].split("/")[2]
    if r.get("kind") == "download":
        dl[h] += 1; nb[h] += r["bytes"]; secs[h] += r["seconds"]; continue
    n[h] += 1; first.setdefault(h, t); last[h] = t
rows = []
for h in sorted(set(n) | set(dl), key=lambda h: -n[h]):
    st = json.loads((P / f"{h.replace(':', '_')}.json").read_text()) if (P / f"{h.replace(':', '_')}.json").exists() else {}
    allowed = st.get("rate", 5.0 if h in big else 1.0)
    span = max(last.get(h, 0) - first.get(h, 0), 60)
    busy = n[h] / span
    rows.append([h, n[h], f"{n[h] / win:.4f}", f"{busy:.4f}", dl[h], nb[h], round(nb[h] / secs[h]) if secs[h] else "", allowed, f"{100 * busy / allowed:.0f}"])
out = R / "data/ops/host_rates.tsv"; out.parent.mkdir(parents=True, exist_ok=True)
fd, tmp = tempfile.mkstemp(dir=out.parent); os.close(fd)
Path(tmp).write_text("\t".join("host requests req_per_s_24h req_per_s_busy downloads bytes bytes_per_s allowed_req_per_s pct_of_allowed_busy".split()) + "\n" + "".join("\t".join(map(str, r)) + "\n" for r in rows))
os.replace(tmp, out); print(len(rows), "hosts ->", out)
