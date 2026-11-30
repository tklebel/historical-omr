"""Linearize eval truth MusicXML with the stock LMX Linearizer (runs in the lmx venv).
usage: lmxenv/python tuplet_share_lin.py out.jsonl manifest.jsonl gt_dir_or_- [tier]"""
import io, json, sys, xml.etree.ElementTree as ET
sys.path.insert(0, "/data/nfs/ruggsea/historical-omr/train")
from lmx.linearization.Linearizer import Linearizer
from lmx.symbolic.MxlFile import MxlFile

def piano_part(src):  # same choice as train/lmxplus_target._piano_part
    mxl = MxlFile(ET.parse(src))
    try: return mxl.get_piano_part()
    except AttributeError:
        parts = mxl.tree.findall("part")
        if len(parts) != 1: raise Exception(f"{len(parts)} parts")
        return parts[0]

out, man, gtdir = sys.argv[1:4]
tier = sys.argv[4] if len(sys.argv) > 4 else None
nfail = 0
with open(out, "w") as f:
    for l in open(man):
        r = json.loads(l)
        if tier and r.get("tier") != tier: continue
        gt = r["gt"] if gtdir == "-" else f"{gtdir}/{r['page_id']}.musicxml"
        try:
            lin = Linearizer(errout=io.StringIO()); lin.process_part(piano_part(gt))
            f.write(json.dumps({"id": r["page_id"], "lmx": " ".join(lin.output_tokens)}) + "\n")
        except Exception as e:
            nfail += 1; print("FAIL", r["page_id"], str(e)[:80], file=sys.stderr)
print("failed", nfail, file=sys.stderr)
