"""Re-derive the class of every catalogue marked refused_robots from data/polite/probe_log.jsonl (T99, Manager 2026-11-12).
A refusal counts as robots only when probe.py logged "robots.txt disallows" for the catalogue's host (reachable Disallow, respected) or
"robots unreadable (status 403)" (anti-bot wall, stays shut per CRAWL spec). Everything else was a worker's say-so or a different cause and goes back to
status 'unreached' with the class in why_unreached so a swarm cell re-searches it:
  html_softnotfound (robots answered an HTML page: counts as unavailable, proceed), unreadable202_or_redirect, tripped (rate breaker, retry),
  no_refusal_logged (no refusal on the host in the probe log: the label is unsupported).
usage: python ops/reclassify_refused.py [--write]   prints the counts; --write updates ops/catalogues.tsv atomically"""
import csv, collections, io, json, os, re, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit
R = Path(__file__).resolve().parent.parent
P = R / "ops/catalogues.tsv"
HR = collections.defaultdict(collections.Counter)
for l in open(R / "data/polite/probe_log.jsonl"):
    try: j = json.loads(l)
    except ValueError: continue
    rf = j.get("refused")
    if not rf or "scheme not allowed" in rf: continue
    h = urlsplit(j["url"]).netloc
    if h:
        HR[h]["disallow" if "robots.txt disallows" in rf else "tripped" if "tripped" in rf else "unreadable403" if "unreadable (status 403)" in rf else "html_softnotfound" if "an HTML page" in rf else "unreadable202_or_redirect" if ("status 202" in rf or "redirect" in rf) else "other"] += 1
ORDER = ["disallow", "unreadable403", "html_softnotfound", "unreadable202_or_redirect", "tripped", "other"]
rows = list(csv.reader(open(P, newline=""), delimiter="\t", quoting=csv.QUOTE_NONE, quotechar="\x01"))
ix = {h: i for i, h in enumerate(rows[0])}
cnt = collections.Counter()
for r in rows[1:]:
    if r[ix["status"]] != "refused_robots" and not r[ix["why_unreached"]].startswith("refusal class "):
        continue
    ev = r[ix["evidence_path"]]; base = ""
    if ev.endswith(".tsv") and os.path.exists(R / ev):
        t = (R / ev).read_text().splitlines(); base = dict(zip(t[0].split("\t"), t[1].split("\t"))).get("base_url", "")
    if not base:
        m = re.search(r"base (https?://[^\s,]+)", r[ix["how"]]); base = m.group(1) if m else ""
    hr = HR.get(urlsplit(base).netloc)
    c = next((k for k in ORDER if hr and k in hr), "no_refusal_logged")
    cnt[c] += 1
    if "--write" in sys.argv:
        if c in ("disallow", "unreadable403"):
            r[ix["status"]] = "refused_robots"; r[ix["why_unreached"]] = f"refusal class {c}: probe.py logged it on {urlsplit(base).netloc}"
        else:
            r[ix["status"]] = "unreached"; r[ix["why_unreached"]] = f"refusal class {c}: not a reachable robots Disallow; re-search by swarm"
for k, v in cnt.most_common(): print(v, k)
if "--write" in sys.argv:
    b = io.StringIO(); csv.writer(b, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_NONE, quotechar="\x01").writerows(rows)
    fd, t = tempfile.mkstemp(dir=P.parent, prefix="catalogues.tsv.tmp"); open(fd, "w", newline="").write(b.getvalue()); os.replace(t, P)
