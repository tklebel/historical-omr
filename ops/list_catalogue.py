"""List a catalogue item by item from an accepted spec (data/sweep/catalogue-list-1112/out/<id>.json).

usage: .venv/bin/python ops/list_catalogue.py ID [--max-pages N]
Walks page1_url, page2_url, then the same URL with the one differing number stepped again, through ops/probe.py
(robots-aware, logged by GRID_TASK=list-<ID>). Stops when a page adds no new id, a page is not a 200, the URL
pattern cannot be stepped (page 1 and page 2 differ in anything but one number: a token or a cursor), or the
page cap is reached; the summary says which. Writes data/enumerations/<ID>.jsonl (one {"id","page"} per
distinct item, atomically) and prints one JSON line: entries_seen, entries_total_known (the spec's hits, a
whole-catalogue count), pages, stopped, share. Re-running rewrites the file from scratch.
"""
import argparse, json, os, re, subprocess, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
SPECS = [ROOT / "data/sweep/catalogue-complete-1113/out", ROOT / "data/sweep/catalogue-list-1112/out"]   # newest grid first
OUT = ROOT / "data/enumerations"


def fetch(url, task):
    with tempfile.NamedTemporaryFile(delete=False) as f:
        tmp = f.name
    env = dict(os.environ, GRID_TASK=task)
    r = subprocess.run([sys.executable, str(ROOT / "ops/probe.py"), url, "--out", tmp], capture_output=True, text=True, timeout=300, env=env)
    head = json.loads(r.stdout.strip().splitlines()[0]) if r.stdout.strip() else {"status": None}
    body = Path(tmp).read_bytes().decode("utf-8", "replace") if head.get("status") == 200 else ""
    os.unlink(tmp)
    return ("refused" if r.returncode == 3 else head.get("status")), body


def step_url(u1, u2, k):
    """URL of page k+1 (k >= 2): the one number that differs between u1 and u2, stepped k times; None if not one number."""
    n1, n2 = re.split(r"(\d+)", u1), re.split(r"(\d+)", u2)
    if u2.startswith(u1) and re.fullmatch(r"[^\d]*\d+", u2[len(u1):]):  # page 1 has no number: page 2 adds "&page=2"
        return re.sub(r"\d+$", str(k + 1), u2)
    if len(n1) != len(n2):
        return None
    diff = [i for i in range(1, len(n1), 2) if n1[i] != n2[i]]
    if len(diff) != 1 or any(n1[i] != n2[i] for i in range(0, len(n1), 2)):
        return None
    i = diff[0]
    a, b = int(n1[i]), int(n2[i])
    n = n1[:]
    n[i] = str(a + (b - a) * k).zfill(len(n1[i]))
    return "".join(n)


def list_pages(u1, u2, rx, cap, task, workers=1, fetch=fetch):
    """Walk the pages in order with `workers` fetching ahead; returns (seen {id: page}, pages, stopped). The answer is the one a single
    worker gives: the first page that is not a 200, adds no new id or cannot be stepped ends the walk, later pages of the batch are dropped.
    The per-host rate is held by ingest/polite.py (one lock per host across all workers), so more workers never raise it past the cap."""
    from concurrent.futures import ThreadPoolExecutor
    seen, pages, stopped = {}, 0, "cap"
    with ThreadPoolExecutor(workers) as ex:
        while pages < cap:
            urls = []
            for i in range(pages, min(pages + workers, cap)):
                u = [u1, u2][i] if i < 2 else step_url(u1, u2, i)
                if not u:
                    break
                urls.append(u)
            if not urls:
                return seen, pages, "cannot_step_url"
            for status, body in list(ex.map(lambda u: fetch(u, task), urls)):
                if status != 200:
                    return seen, pages, f"http_{status}"
                pages += 1
                new = [x for x in dict.fromkeys(m.group(1) if m.groups() else m.group(0) for m in rx.finditer(body)) if x not in seen]
                for x in new:
                    seen[x] = pages
                if not new:
                    return seen, pages, "no_new_ids"
            if len(urls) < workers and pages < cap:
                return seen, pages, "cannot_step_url"
    return seen, pages, stopped


def workers_for(url, requested):
    """Several workers only on big infrastructure (registry/big_hosts.txt) with no robots delay: elsewhere one (a 5 s delay makes more useless)."""
    if requested:
        return requested
    big = {l.split("#")[0].strip() for l in (ROOT / "registry/big_hosts.txt").read_text().splitlines()}
    return 4 if urlsplit(url).netloc in big else 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("id")
    ap.add_argument("--max-pages", type=int, default=0)
    ap.add_argument("--workers", type=int, default=0, help="default: 4 on hosts in registry/big_hosts.txt, else 1 (workers_per_host)")
    a = ap.parse_args()
    src, spec = next((d.parent.name, sp) for d in SPECS if (d / f"{a.id}.json").exists() for sp in [json.loads((d / f"{a.id}.json").read_text())] if sp.get("status") in ("spec", "spec_no_total"))
    if spec["status"] not in ("spec", "spec_no_total"):
        sys.exit(f"{a.id}: status {spec['status']}, nothing to list")
    rx = re.compile(spec["item_regex"])
    hits, size = int(spec.get("hits") or 0), max(1, int(spec.get("page_size") or 1))   # hits 0 = no total stated
    cap = a.max_pages or min(2000, hits // size + 3)
    u1, u2 = spec["page1_url"], spec["page2_url"]
    seen, pages, stopped = list_pages(u1, u2, rx, cap, f"list-{a.id}", workers_for(u1, a.workers))
    OUT.mkdir(parents=True, exist_ok=True)
    tmp = OUT / f".{a.id}.jsonl.tmp"
    tmp.write_text("".join(json.dumps({"id": x, "page": p}) + "\n" for x, p in seen.items()))
    tmp.replace(OUT / f"{a.id}.jsonl")
    print(json.dumps({"catalogue": a.id, "entries_seen": len(seen), "entries_total_known": hits, "pages": pages,
                      "stopped": stopped, "share": round(min(1.0, len(seen) / hits), 4) if hits else None, "src": src}))
    if stopped == "http_refused":
        sys.exit(3)   # robots refusal or tripped host (wall): units carry RestartPreventExitStatus=3; any other stop restarts


if __name__ == "__main__":
    main()
