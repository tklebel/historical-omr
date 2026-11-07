"""Funnel ledger of score-source candidates: one row per source found by the find grids (data/sweep/find, cells
COUNTRY.kind; data/sweep/find-early, cells notation.place: kind early_<notation>, country empty), one state.
States: found -> (acquire) to_verify / to_download / rejected:<reason> / needs_access (in funnel.tsv.acquire.tsv,
written by ~/claude-code-config/bin/acquire.py apply) -> downloaded -> ingested (set here by the downloader/ingest).
Only cells the grid accepted are read; a source is identified by its normalised URL, so a source found by two cells is
one row (both cells in found_in). Rows already in the ledger keep their state; new rows are appended as `found`,
transcribed sources first. Idempotent; atomic write.

usage: python data/sweep/build_funnel.py
"""
import csv
import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
FINDS = [HERE / "find", HERE / "find-early", HERE / "find-rerun", HERE / "find-early-rerun", HERE / "find-big", HERE / "find-1103"]   # reruns: cells that had no source rows
LEDGER = HERE / "funnel.tsv"
COLS = "id name url kind country transcribed format access licence items items_url notes found_in found_at state reason".split()   # 11-07: shared state names (DATASET_ACCOUNTING_DESIGN) + reason, written by ops/size.py --write-ledger


def norm(u: str) -> str:
    return u.strip().rstrip("/").removeprefix("https://").removeprefix("http://").removeprefix("www.").lower()


def accepted_cells() -> dict:
    """(grid dir, cell) -> time accepted, for cells whose output exists."""
    out = {}
    for find in FINDS:
        if (find / "ledger.jsonl").exists():
            for r in map(json.loads, open(find / "ledger.jsonl")):
                if r.get("verdict") == "accepted":
                    out[(find, r["id"])] = r["ts"]
        redo = find / "redo.txt"   # accepted cells later found to rest on placeholder evidence: re-run, not harvested
        for cell in (redo.read_text().split() if redo.exists() else []):
            out.pop((find, cell), None)
    return {k: t for k, t in out.items() if (k[0] / "out" / f"{k[1]}.tsv").exists()}


def main():
    old = list(csv.DictReader(open(LEDGER), delimiter="\t")) if LEDGER.exists() else []
    by_url = {norm(r["url"]): r for r in old}
    new = {}
    for (find, cell), ts in sorted(accepted_cells().items()):
        a, b = cell.split(".", 1)
        country, kind = ("", f"early_{a}") if find.name.startswith("find-early") else ("", f"big_{a}") if find.name == "find-big" else (a, b)
        for d in csv.DictReader(open(find / "out" / f"{cell}.tsv"), delimiter="\t"):
            if d["name"] in ("NONE", "DEFER") or not d["url"]:
                continue
            key = norm(d["url"])
            row = by_url.get(key) or new.get(key)
            if row:
                if cell not in row["found_in"].split():
                    row["found_in"] += " " + cell
                continue
            new[key] = {"id": f"{key.split('/')[0]}-{hashlib.sha1(key.encode()).hexdigest()[:8]}", "kind": kind,
                        "country": country, "found_in": cell, "found_at": ts, "state": "found", "reason": "new",
                        **{k: d[k] for k in "name url transcribed format access licence items items_url".split()},
                        "notes": f"transcribed={d['transcribed']}; format={d['format']}; access={d['access']}; "
                                 f"items={d['items'] or '?'}; {d['note']}"}
    rank = {"yes": 0, "unknown": 1, "no": 2}
    rows = old + sorted(new.values(), key=lambda r: (rank.get(r["transcribed"], 1), r["id"]))
    tmp = LEDGER.with_name(".funnel.tsv.tmp")
    with open(tmp, "w", newline="") as f:
        w = csv.DictWriter(f, COLS, delimiter="\t", lineterminator="\n")
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, LEDGER)
    states = {}
    for r in rows:
        states[r["state"]] = states.get(r["state"], 0) + 1
    print(json.dumps({"rows": len(rows), "new": len(new), "states": states}))


if __name__ == "__main__":
    main()
