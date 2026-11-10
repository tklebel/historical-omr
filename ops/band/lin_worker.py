# runs in the lmx venv: musicxml path(s) on argv -> writes <out_dir>/<page>.lmx ; failures to <out_dir>/<page>.err
import sys, io, xml.etree.ElementTree as ET
from pathlib import Path
from lmx.linearization.Linearizer import Linearizer
from lmx.symbolic.MxlFile import MxlFile
out = Path(sys.argv[1])
for line in sys.stdin:
    pid, path = line.split()
    if (out / f"{pid}.lmx").exists() or (out / f"{pid}.err").exists():
        continue
    try:
        mxl = MxlFile(ET.parse(path))
        try:
            part = mxl.get_piano_part()
        except Exception:
            part = mxl.tree.find("part")
        errs = io.StringIO()
        lin = Linearizer(errout=errs)
        lin.process_part(part)
        (out / f"{pid}.lmx").write_text(" ".join(lin.output_tokens))
        if errs.getvalue():
            (out / f"{pid}.warn").write_text(errs.getvalue()[:500])
    except Exception as e:
        (out / f"{pid}.err").write_text(repr(e)[:300])
