"""Cut systems (all parts of one engraved system, from the <print new-system> breaks of the MuseScore export) out of the OpenScore Lieder and
String Quartets sources, for the LMX-multi token-cost and floor measurements (docs/reviews/multipart_feasibility_1130.md). Writes MusicXML per system
and a manifest in the format ops/score_manifest.py reads. One random system per score, seeded.
usage: python ops/multipart_systems.py lieder|quartets N OUT_DIR [--min-parts 2] [--lyrics]"""
import argparse, glob, json, random, sys, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT))
import render_lines as rl
SRC = {"lieder": ROOT / "data/raw/github.com/OpenScore__Lieder@38c5db510224/scores", "quartets": ROOT / "data/raw/github.com/OpenScore__StringQuartets@9be3df2ace48/scores"}
ap = argparse.ArgumentParser()
ap.add_argument("kind"); ap.add_argument("n", type=int); ap.add_argument("out"); ap.add_argument("--min-parts", type=int, default=1); ap.add_argument("--lyrics", action="store_true")
a = ap.parse_args()
files = sorted(glob.glob(str(SRC[a.kind] / "**/*.mxl"), recursive=True))
random.Random(0).shuffle(files)
out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
import collections
why_c = collections.Counter()
rows, seen = [], 0
for f in files:
    if len(rows) == a.n:
        break
    seen += 1
    z = zipfile.ZipFile(f)
    raw = z.read(next(n for n in z.namelist() if not n.startswith("META-INF") and n.endswith(".xml")))
    root = ET.fromstring(raw)
    parts = root.findall("part")
    if len(parts) < a.min_parts or (a.lyrics and root.find(".//lyric") is None):
        why_c['parts_or_lyrics'] += 1
        continue
    flags = rl.flags_of_first_part(root)
    if not any(flags):  # exports without breaks: the layout Verovio chooses, as the builder does for its Verovio half
        flags, why = rl.verovio_flags(raw, f, len(rl.measures_of(parts[0])))
        if why:
            why_c[why] += 1
            continue
    rl.apply_breaks(root, flags)
    systems, why = rl.split_systems(root)
    if why or not systems:
        why_c[why or 'no systems'] += 1
        continue
    pi, part_elems = random.Random(f).choice(systems)
    xml = rl.system_xml(root, part_elems)
    if len(ET.fromstring(xml).findall(".//note")) < 8:
        why_c['few_notes'] += 1
        continue
    pid = f"{a.kind}{len(rows):04d}"
    (out / f"{pid}.musicxml").write_bytes(xml)
    rows.append({"page_id": pid, "tier": "tuning", "gt": str(out / f"{pid}.musicxml"), "source": str(Path(f).relative_to(SRC[a.kind])), "n_parts": len(parts)})
(out / "manifest.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
print(dict(why_c)); print(json.dumps({"scores_looked_at": seen, "systems": len(rows), "files_total": len(files)}))
