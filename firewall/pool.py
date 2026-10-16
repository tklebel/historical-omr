"""Training pools, built only through the firewall (G6). Two pools exist so far:

- scans: every stored page of the unlabelled scan downloads (data/ledger/scans_pages_<library>), minus every page of
  a source item listed in firewall/excluded_source_items.txt (whole books that hold an eval page; DECISIONS
  2026-10-11 ~21:05Z, the MZK books of MusiCorpus test + validation).
- pdmx: PDMX.csv rows, minus every row whose work keys (firewall.keys.work_keys) meet a work of any eval set
  (eval/eval_works.jsonl; DECISIONS 2026-10-11 ~19:50Z).

Each build writes data/pools/<name>.jsonl and <name>.summary.json atomically, and re-checks its own output against
the exclusions before the rename: a pool that still holds an excluded item is never written.

usage: python firewall/pool.py scans | pdmx <PDMX.csv>
"""
import csv
import json
import os
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from firewall.keys import work_keys  # noqa: E402
from ingest import store  # noqa: E402

EXCLUDED = ROOT / "firewall" / "excluded_source_items.txt"
EVAL_WORKS = ROOT / "eval" / "eval_works.jsonl"
CALIBRATION_WORKS = ROOT / "eval" / "calibration_works.jsonl"   # never trains either (G7)
SOURCE_PREFIX = {"mzk-kramerius": "mzk"}   # library id -> prefix used in excluded_source_items.txt; default: the id


def source_key(library: str, item_id: str) -> str:
    return f"{SOURCE_PREFIX.get(library, library)}:{item_id}"


def excluded_items() -> set[str]:
    keys = {line.strip() for line in EXCLUDED.read_text().splitlines() if line.strip() and not line.startswith("#")}
    bad = [k for k in keys if ":" not in k]
    if bad:
        raise ValueError(f"excluded item without a library prefix: {bad[:3]}")
    return keys


def scan_libraries() -> list[str]:
    return sorted(p.name.removeprefix("scans_pages_") for p in (store.ROOT / "ledger").glob("scans_pages_*"))


def scan_pool(libraries: list[str], excluded: set[str]) -> tuple[list[dict], Counter]:
    known = {SOURCE_PREFIX.get(lib, lib) for lib in libraries}
    unknown = {k.split(":", 1)[0] for k in excluded} - known
    if unknown:   # a typo in a prefix would silently exclude nothing
        raise ValueError(f"excluded_source_items.txt names libraries with no scan ledger: {sorted(unknown)}")
    rows, dropped = [], Counter()
    for lib in libraries:
        for r in store.Ledger(f"scans_pages_{lib}").latest().values():
            if r["status"] != "done":
                continue
            if source_key(lib, r["item_id"]) in excluded:
                dropped[f"{lib}: excluded source item"] += 1
                continue
            rows.append({"library": lib, "item_id": r["item_id"], "page_index": r["page_index"], "sha": r["sha"],
                         "rights": r.get("rights", "")})
    return rows, dropped


def eval_work_keys() -> set[str]:
    keys = set()
    lines = EVAL_WORKS.read_text().splitlines()
    if CALIBRATION_WORKS.exists():
        lines += CALIBRATION_WORKS.read_text().splitlines()
    for line in lines:
        w = json.loads(line)
        if w.get("composer") or w.get("firewall_title"):
            keys |= work_keys({"composer": w.get("composer", ""), "title": w.get("firewall_title", "")})
    return keys


def pdmx_row_keys(row: dict) -> set[str]:
    keys = set()
    for title in {row["title"], row["song_name"]} - {""}:
        keys |= work_keys({"composer": row["composer_name"] or row["artist_name"], "title": title})
    return keys


def pdmx_pool(pdmx_csv: Path, eval_keys: set[str]) -> tuple[list[dict], Counter]:
    csv.field_size_limit(1 << 30)
    rows, dropped = [], Counter()
    for row in csv.DictReader(open(pdmx_csv, newline="")):
        if pdmx_row_keys(row) & eval_keys:
            dropped["pdmx: work of an eval set"] += 1
            continue
        rows.append({"path": row["path"], "mxl": row["mxl"], "license": row["license"]})
    return rows, dropped


def write_pool(name: str, rows: list[dict], summary: dict) -> Path:
    out = store.ROOT / "pools"
    out.mkdir(parents=True, exist_ok=True)
    for fname, text in ((f"{name}.jsonl", "".join(json.dumps(r) + "\n" for r in rows)),
                        (f"{name}.summary.json", json.dumps(summary, indent=1) + "\n")):
        tmp = out / f".{fname}.tmp"
        tmp.write_text(text)
        os.replace(tmp, out / fname)
    return out / f"{name}.jsonl"


def build(name: str, pdmx_csv: Path | None = None) -> Path:
    if name == "scans":
        excluded = excluded_items()
        rows, dropped = scan_pool(scan_libraries(), excluded)
        excluded_ids = {k.split(":", 1)[1] for k in excluded}   # independent of source_key: any library, same id
        leaked = [r for r in rows if r["item_id"] in excluded_ids]
        sources = {"excluded_source_items": str(EXCLUDED.relative_to(ROOT)), "n_excluded_items": len(excluded)}
    elif name == "pdmx":
        eval_keys = eval_work_keys()
        rows, dropped = pdmx_pool(pdmx_csv, eval_keys)
        kept_paths = {r["path"] for r in rows}   # second, independent pass over the csv
        csv.field_size_limit(1 << 30)
        leaked = [row["path"] for row in csv.DictReader(open(pdmx_csv, newline=""))
                  if row["path"] in kept_paths and pdmx_row_keys(row) & eval_keys]
        sources = {"pdmx_csv": str(pdmx_csv), "eval_works": str(EVAL_WORKS.relative_to(ROOT))}
    else:
        raise SystemExit(f"unknown pool {name!r}; known: scans, pdmx")
    if leaked:
        raise RuntimeError(f"pool {name} still holds {len(leaked)} excluded rows, e.g. {leaked[:2]}; nothing written")
    per = Counter(r.get("library", "pdmx") for r in rows)
    summary = {"pool": name, "n_rows": len(rows), "per_source": dict(per), "dropped": dict(dropped), **sources}
    path = write_pool(name, rows, summary)
    print(json.dumps(summary))
    return path


if __name__ == "__main__":
    build(sys.argv[1], Path(sys.argv[2]) if len(sys.argv) > 2 else None)
