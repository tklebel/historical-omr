"""G6 work-level exclusion for OLiMPiC 1.0 synthetic train (issue #28). OLiMPiC is made from OpenScore Lieder, so a
training song can be a work of an eval set even under another score id. Same rule as eval/ingest_calibration_olimpic.py:
a song is excluded when its IMSLP file is an eval page's IMSLP file or its work (firewall.keys.work_keys) is an eval
work; here the eval works also include the songs of the olimpic-scanned tuning/confirm lines.

Output: data/datasets/olimpic-synthetic/work_exclusion.json {"excluded_songs": {score id: "composer / title"},
"excluded_lines": [...]} (atomic). train/train_smt.py drops these lines with the leak_check.json ones.
usage: python train/olimpic_work_exclusion.py
"""
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval.ingest_calibration_olimpic import eval_works, song_meta  # noqa: E402
from firewall.keys import work_keys  # noqa: E402

meta = song_meta(ROOT / "data" / "raw" / "github.com" / "OpenScore__Lieder@38c5db510224")
keys, imslp = eval_works()
dev_songs = {json.loads(l)["song"] for l in open(ROOT / "data" / "eval" / "olimpic-scanned" / "manifest.jsonl")}
for s in dev_songs:
    keys |= work_keys({"composer": meta[s]["composer"], "title": meta[s]["firewall_title"]})
    imslp.add(meta[s]["imslp_file"])
imslp.discard(0)
rows = [json.loads(l) for l in open(ROOT / "data" / "datasets" / "olimpic-synthetic" / "train.jsonl")]
songs = {}
for sid in sorted({r["score"] for r in rows}):
    m = meta[sid]
    if m["imslp_file"] in imslp or work_keys({"composer": m["composer"], "title": m["firewall_title"]}) & keys:
        songs[sid] = f"{m['composer']} / {m['title']}"
lines = [r["id"] for r in rows if r["score"] in songs]
out = ROOT / "data" / "datasets" / "olimpic-synthetic" / "work_exclusion.json"
tmp = out.with_name(".work_exclusion.json.tmp")
tmp.write_text(json.dumps({"excluded_songs": songs, "excluded_lines": lines}, indent=0))
os.replace(tmp, out)
print(f"excluded {len(songs)} of {len({r['score'] for r in rows})} songs, {len(lines)} of {len(rows)} lines")
