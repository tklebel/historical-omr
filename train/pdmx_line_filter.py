"""Stage-1b exclusions for the PDMX piano lines (data/datasets/pdmx-piano-norm), written as work_exclusion.json, which
train/train_smt.excluded() already reads. Three reasons, each counted:
  - eval_work: the score's work (firewall.keys.work_keys of composer + title or song name) is an eval work, now
    including the songs of the olimpic-scanned tuning/confirm lines (the builder checked eval/eval_works.jsonl only);
  - two_tracks: the score has 2 PDMX tracks. Measured 2026-10-17: both staves start in treble clef in 33% of these lines
    against 10% for 1-track scores, so many are duets or melody pairs, not piano;
  - too_long: more than 8 barlines in the line (5.3% of lines; a unit with a spine split or a held tie could not be cut,
    giving up to 35 measures, unlike one engraved system).

usage: python train/pdmx_line_filter.py   -> data/datasets/pdmx-piano-norm/work_exclusion.json (atomic)
"""
import csv
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.ingest_calibration_olimpic import eval_works, song_meta  # noqa: E402
from firewall.keys import work_keys  # noqa: E402

MAX_BARLINES = 8
csv.field_size_limit(1 << 30)

keys, _ = eval_works()
meta = song_meta(ROOT / "data" / "raw" / "github.com" / "OpenScore__Lieder@38c5db510224")
for s in {json.loads(l)["song"] for l in open(ROOT / "data" / "eval" / "olimpic-scanned" / "manifest.jsonl")}:
    keys |= work_keys({"composer": meta[s]["composer"], "title": meta[s]["firewall_title"]})

scores = {}
for r in csv.DictReader(open(ROOT / "data" / "raw" / "zenodo.org" / "15571083@r4" / "PDMX.csv", newline="")):
    sid = r["mxl"].split("/")[-1].removesuffix(".mxl")
    wk = set()
    for title in {r["title"], r["song_name"]} - {"", "NA"}:
        wk |= work_keys({"composer": r["composer_name"] or r["artist_name"], "title": title})
    scores[sid] = (r["n_tracks"], bool(wk & keys))

dst = ROOT / "data" / "datasets" / "pdmx-piano-norm"
reasons, lines = {}, {}
for r in map(json.loads, open(dst / "train.jsonl")):
    n_tracks, is_eval = scores[r["score"]]
    why = ("eval_work" if is_eval else "two_tracks" if n_tracks == "2"
           else "too_long" if sum(l.startswith("=") for l in r["ekern"].split("\n")) > MAX_BARLINES else None)
    if why:
        lines[r["id"]] = why
        reasons[why] = reasons.get(why, 0) + 1
out = dst / "work_exclusion.json"
tmp = out.with_name(".work_exclusion.json.tmp")
tmp.write_text(json.dumps({"reasons": reasons, "max_barlines": MAX_BARLINES, "excluded_lines": sorted(lines)}, indent=0))
os.replace(tmp, out)
print(json.dumps({"excluded": len(lines), **reasons}))
