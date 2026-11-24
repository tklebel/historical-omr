"""T193 variant B: post-process copista MusicXML, keep only the part with 2 staves (the last one if several);
if no part has 2 staves, keep the last two parts. Other parts are removed from part-list and body.
usage: python ops/copcrop_dropextra.py <src dir> <dst dir>"""
import sys, shutil
from pathlib import Path
import xml.etree.ElementTree as ET

def staves(p):
    a = next(p.iter("attributes"), None)
    return int(a.findtext("staves") or 1) if a is not None else 0

src, dst = Path(sys.argv[1]), Path(sys.argv[2])
dst.mkdir(parents=True, exist_ok=True)
changed = 0
for f in sorted(src.glob("*.musicxml")):
    out = dst / f.name
    try:
        tree = ET.parse(f); root = tree.getroot()
    except ET.ParseError:
        shutil.copyfile(f, out); continue
    parts = root.findall("part")
    if len(parts) <= 1:
        shutil.copyfile(f, out); continue
    two = [p for p in parts if staves(p) == 2]
    keep = [two[-1]] if two else parts[-2:]
    if len(keep) == len(parts):
        shutil.copyfile(f, out); continue
    ids = {p.get("id") for p in keep}
    for p in parts:
        if p not in keep:
            root.remove(p)
    pl = root.find("part-list")
    for sp in pl.findall("score-part"):
        if sp.get("id") not in ids:
            pl.remove(sp)
    if len(keep) == 1:                                  # a brace group around a single part is meaningless
        for g in pl.findall("part-group"):
            pl.remove(g)
    tree.write(out, encoding="UTF-8", xml_declaration=True)
    changed += 1
print(changed, "files changed")
