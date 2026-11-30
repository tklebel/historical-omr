"""MusicXML folder -> plain LMX jsonl, with the lmx package (run in data/tools/lmxenv python, same part choice as ops/convert_sources.py).
usage: lmxenv/bin/python ops/complement_linearize.py <musicxml dir> <out.jsonl>   rows {"page_id", "lmx"} or {"page_id", "error"}; a missing file = no row."""
import io, json, sys, xml.etree.ElementTree as ET
from pathlib import Path
from lmx.linearization.Linearizer import Linearizer
from lmx.symbolic.MxlFile import MxlFile
src, out = Path(sys.argv[1]), Path(sys.argv[2])
rows = []
for f in sorted(src.glob("*.musicxml")):
    try:
        mxl = MxlFile(ET.parse(f))
        try:
            part = mxl.get_piano_part()
        except AttributeError:
            parts = mxl.tree.findall("part")
            if len(parts) != 1:
                raise Exception(f"{len(parts)} parts")
            part = parts[0]
        lin = Linearizer(errout=io.StringIO()); lin.process_part(part)
        rows.append({"page_id": f.stem, "lmx": " ".join(lin.output_tokens)})
    except Exception as e:
        rows.append({"page_id": f.stem, "error": f"{type(e).__name__}: {str(e)[:80]}"})
tmp = out.with_suffix(".tmp"); tmp.write_text("".join(json.dumps(r) + "\n" for r in rows)); tmp.replace(out)
print(len(rows), "rows,", sum("error" in r for r in rows), "errors")
