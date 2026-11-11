"""T96: full listing of archive.org items for one advancedsearch query through ops/probe.py (robots-aware, logged). advancedsearch refuses paging past 10,000 results
(HTTP 507 at page 21 of 500), so the query is split by date range until each part has <= 9,500 hits; items with no date are one more part.
Writes data/enumerations/archive_org_<name>.jsonl (one line per item: identifier, title, creator, date, mediatype, licenseurl; deduplicated by identifier) atomically at
the end and prints numFound of the whole query against distinct items listed.
usage: python ops/enumerate_archive_org.py NAME 'QUERY'   e.g. sheet_music 'subject:"sheet music"'"""
import datetime
import json
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

root = Path(__file__).resolve().parent.parent
name, base = sys.argv[1], sys.argv[2]
LIMIT = 9500


def fetch(q: str, page: int, rows: int) -> dict:
    url = ("https://archive.org/advancedsearch.php?q=" + quote(q) + "&fl[]=identifier&fl[]=title&fl[]=creator&fl[]=date&fl[]=mediatype&fl[]=licenseurl"
           f"&sort[]=identifier+asc&rows={rows}&page={page}&output=json")
    with tempfile.NamedTemporaryFile(suffix=".json") as t:
        p = subprocess.run([sys.executable, str(root / "ops/probe.py"), url, "--out", t.name], capture_output=True, text=True,
                           env={"GRID_TASK": f"enum.archive_org.{name}", "PATH": "/usr/bin:/bin"})
        head = json.loads(p.stdout.splitlines()[0]) if p.stdout else {}
        if p.returncode or head.get("status") != 200:
            sys.exit(f"{q} page {page}: rc {p.returncode} {head.get('status')} {p.stderr[-200:]}")
        return json.load(open(t.name))["response"]


def listing(q: str) -> list:
    out, page = [], 1
    while True:
        d = fetch(q, page, 500)
        out += d["docs"]
        if not d["docs"] or len(out) >= d["numFound"]:
            return out
        page += 1


def split(lo: datetime.date, hi: datetime.date, parts: list):
    q = f'({base}) AND date:[{lo.isoformat()} TO {hi.isoformat()}]'
    n = fetch(q, 1, 0)["numFound"]
    if n <= LIMIT:
        parts.append((q, n))
    else:
        assert hi > lo, (q, n)
        mid = lo + (hi - lo) // 2
        split(lo, mid, parts)
        split(mid + datetime.timedelta(days=1), hi, parts)


whole = fetch(base, 1, 0)["numFound"]
parts = []
split(datetime.date(1000, 1, 1), datetime.date(2030, 12, 31), parts)
parts.append((f"({base}) AND -date:[* TO *]", fetch(f"({base}) AND -date:[* TO *]", 1, 0)["numFound"]))
rows, short = {}, []
for q, n in parts:
    if n:
        got = {r["identifier"]: r for r in listing(q)}
        short.append((q, n, len(got)))
        rows.update(got)
out = root / f"data/enumerations/archive_org_{name}.jsonl"
tmp = out.with_suffix(".tmp")
tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows.values()))
tmp.replace(out)
print(json.dumps({"query": base, "numFound": whole, "sum_of_parts": sum(n for _, n in parts), "parts": len(parts), "distinct_listed": len(rows), "parts_short": [x for x in short if x[2] < x[1]]}))
