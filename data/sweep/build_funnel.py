"""Funnel ledger of score-source candidates: one row per source found by the find grid (data/sweep/find), one state.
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
FIND = HERE / "find"
LEDGER = HERE / "funnel.tsv"
COLS = "id name url kind country transcribed format access licence items items_url notes found_in found_at state".split()


def norm(u: str) -> str:
    return u.strip().rstrip("/").removeprefix("https://").removeprefix("http://").removeprefix("www.").lower()


def accepted_cells() -> dict:
    out = {}
    for r in map(json.loads, open(FIND / "ledger.jsonl")):
        if r.get("verdict") == "accepted":
            out[r["id"]] = r["ts"]
    return {c: t for c, t in out.items() if (FIND / "out" / f"{c}.tsv").exists()}


def main():
    old = list(csv.DictReader(open(LEDGER), delimiter="\t")) if LEDGER.exists() else []
    by_url = {norm(r["url"]): r for r in old}
    new = {}
    for cell, ts in sorted(accepted_cells().items()):
        country, kind = cell.split(".", 1)
        for d in csv.DictReader(open(FIND / "out" / f"{cell}.tsv"), delimiter="\t"):
            if d["name"] in ("NONE", "DEFER") or not d["url"]:
                continue
            key = norm(d["url"])
            row = by_url.get(key) or new.get(key)
            if row:
                if cell not in row["found_in"].split():
                    row["found_in"] += " " + cell
                continue
            new[key] = {"id": f"{key.split('/')[0]}-{hashlib.sha1(key.encode()).hexdigest()[:8]}", "kind": kind,
                        "country": country, "found_in": cell, "found_at": ts, "state": "found",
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
