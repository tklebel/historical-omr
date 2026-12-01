"""FROZEN copy of scripts/e9_truth_lmx.py: linearise MusicXML files (here: the external systems' predictions) to LMX with the lmx package.
Runs in the lmx env. Usage: e9_truth_lmx.py <gt_list.jsonl> <out.jsonl>"""
import sys, json, io, contextlib
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from lmx.linearization.Linearizer import Linearizer
from lmx.symbolic.MxlFile import MxlFile


def one(r):
    try:
        mxl = MxlFile(ET.parse(r["gt"]))
        try:
            part = mxl.get_piano_part()
        except Exception:
            part = mxl.tree.find("part")
        err = io.StringIO()
        lin = Linearizer(errout=err); lin.process_part(part)
        return {"page_id": r["page_id"], "lmx": " ".join(lin.output_tokens), "warnings": len(err.getvalue().splitlines())}
    except Exception as e:
        return {"page_id": r["page_id"], "error": repr(e)[:200]}


if __name__ == "__main__":
    rows = [json.loads(l) for l in open(sys.argv[1])]
    with Pool(32) as p, open(sys.argv[2], "w") as f:
        for res in p.imap_unordered(one, rows, chunksize=8):
            f.write(json.dumps(res) + "\n")
    print("DONE", len(rows))
