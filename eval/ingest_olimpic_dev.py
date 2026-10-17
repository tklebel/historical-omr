"""olimpic-scanned eval set (issue #28): the OLiMPiC 1.0 Scanned lines of olimpic-scanned-calib as model-selection sets.
dev split -> tier "tuning" (tuning-dev, all selection), test split -> tier "confirm" (confirmation-dev, once per stage).
Same images and answers as the calibration set (calibration measured checkers and teachers, never chose a model).
Lieder eval works are already excluded there (26 songs). A line whose answer has the same notes as an earlier line
(a repeat printed twice) is left out, keeping the first; tuning rows come first, so a repeat never spans tiers. Output: data/eval/olimpic-scanned/manifest.jsonl (atomic).

usage: python eval/ingest_olimpic_dev.py
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.harness import DATA, _music_key, load_manifest  # noqa: E402

TIER = {"olimpic-scanned-dev": "tuning", "olimpic-scanned-test": "confirm"}
calib = [json.loads(l) for l in (DATA / "calibration" / "olimpic-scanned-calib" / "manifest.jsonl").read_text().splitlines()]
rows = [{"page_id": r["page_id"], "gt": r["gt"], "image": r["image"], "image_sha256": r["image_sha256"],
         "archive": "olimpic-scanned", "tier": TIER[r["archive"]], "song": r["source_filename"].split("/")[1],
         "source_filename": r["source_filename"]} for r in calib]
rows.sort(key=lambda r: (r["tier"] != "tuning", r["page_id"]))
seen, kept = set(), []
for r in rows:
    k = tuple(_music_key(r))
    if k and k in seen:
        continue
    seen.add(k)
    kept.append(r)
print("left out as repeated music:", {t: sum(r["tier"] == t for r in rows) - sum(r["tier"] == t for r in kept) for t in TIER.values()})
rows = kept
out = DATA / "eval" / "olimpic-scanned" / "manifest.jsonl"
out.parent.mkdir(parents=True, exist_ok=True)
tmp = out.with_name(".manifest.jsonl.tmp")
tmp.write_text("".join(json.dumps(r) + "\n" for r in rows))
os.replace(tmp, out)
for t in ("tuning", "confirm"):
    m = load_manifest("olimpic-scanned", t)   # runs the harness's duplicate and cross-set checks
    print(t, len(m), "lines,", len({r["song"] for r in m}), "songs")
