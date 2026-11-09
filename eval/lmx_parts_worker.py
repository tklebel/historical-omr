"""Runs inside the LMX venv (data/tools/lmxenv, package `lmx`); called by eval/page_floor.py through a subprocess.
  linearize <musicxml> ...      stdout: JSON list, one entry per file = list of LMX strings, one per <part> (a per-part Linearizer run)
  delinearize <out.musicxml>    stdin: JSON list of LMX strings (one per part) -> one MusicXML with one <part> per string (lenient Delinearizer)
Exit 2 with a message on stderr when a part yields no note or rest."""
import io
import json
import sys
import xml.etree.ElementTree as ET

from lmx.linearization.Delinearizer import Delinearizer
from lmx.linearization.Linearizer import Linearizer


def linearize(path):
    out = []
    for part in ET.parse(path).getroot().findall("part"):
        lin = Linearizer(errout=io.StringIO(), fail_on_unknown_tokens=False)
        lin.process_part(part)
        out.append(" ".join(lin.output_tokens))
    return out


def delinearize(texts, out_path):
    root = ET.Element("score-partwise", version="3.1")
    plist = ET.SubElement(root, "part-list")
    parts = []
    for i, text in enumerate(texts, 1):
        d = Delinearizer(errout=io.StringIO())
        d.process_text(text)
        if d.part_element.find(".//note") is None:
            sys.exit(f"part {i}: no notes or rests produced")
        d.part_element.attrib["id"] = f"P{i}"
        sp = ET.SubElement(plist, "score-part", id=f"P{i}")
        ET.SubElement(sp, "part-name").text = f"Part {i}"
        parts.append(d.part_element)
    root.extend(parts)
    ET.ElementTree(root).write(out_path + ".tmp", encoding="utf-8", xml_declaration=True)
    import os
    os.replace(out_path + ".tmp", out_path)


if __name__ == "__main__":
    if sys.argv[1] == "linearize":
        print(json.dumps([linearize(p) for p in sys.argv[2:]]))
    else:
        try:
            delinearize(json.loads(sys.stdin.read()), sys.argv[2])
        except SystemExit:
            raise
        except Exception as e:
            sys.exit(f"delinearize failed: {type(e).__name__}: {str(e)[:150]}")
