"""Merge sweep batch outputs into registry/sweep/candidates.jsonl, one row per host, dropping hosts already covered.

usage: python registry/sweep/merge.py <batch.jsonl> ...   (lines that are not JSON objects are counted and skipped)
"""
import json
import sys
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).parent


def host(url: str) -> str:
    return urlsplit(url if "://" in url else "https://" + url).netloc.lower().removeprefix("www.")


covered = {l.split("\t")[0] for l in (HERE / "covered_hosts.txt").read_text().splitlines() if l}
out, stats = {}, {"rows": 0, "not_json": 0, "already_covered": 0, "duplicate_in_sweep": 0}
for f in sys.argv[1:]:
    for line in Path(f).read_text().splitlines():
        line = line.strip().rstrip(",")
        if not line.startswith("{"):
            continue
        try:
            r = json.loads(line)
        except json.JSONDecodeError:
            stats["not_json"] += 1
            continue
        stats["rows"] += 1
        h = host(r.get("url") or "")
        if h in covered:
            stats["already_covered"] += 1
        elif h in out:
            stats["duplicate_in_sweep"] += 1
        else:
            out[h] = dict(r, host=h, batch=Path(f).name, checked_by_claude=False)
(HERE / "candidates.jsonl").write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out.values()))
print(json.dumps(dict(stats, new_hosts=len(out))))
