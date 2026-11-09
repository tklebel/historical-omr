"""Counts per funnel state, with the stages after to_download (downloaded, converted, in_dataset) from data/sweep/funnel_stage.tsv.
A stage row counts only if its evidence path exists. usage: python ops/funnel_counts.py"""
import csv
import collections
from pathlib import Path

root = Path(__file__).resolve().parent.parent
states = {r["id"]: r["state"] for r in csv.DictReader(open(root / "data/sweep/funnel.tsv.acquire.tsv"), delimiter="\t")}
stage = {}
for r in csv.DictReader(open(root / "data/sweep/funnel_stage.tsv"), delimiter="\t"):
    assert r["id"] in states and states[r["id"]] in ("to_download", "rejected:round_trip"), r
    ev = root / r["evidence"]
    quarantined = not ev.exists() and (root / "data/quarantine" / ev.name).exists()   # ricercar: moved 11-08 (D-2026-11-08-f), not counted
    assert ev.exists() or quarantined, r
    if states[r["id"]] == "to_download":
        stage[r["id"]] = "quarantined" if quarantined else r["stage"]
counts = collections.Counter(stage.get(i, s) for i, s in states.items())
print(len(states), "candidates:", dict(sorted(counts.items(), key=lambda kv: -kv[1])), "| converted and in_dataset: 0 rows have evidence" if not {"converted", "in_dataset"} & set(stage.values()) else "")
