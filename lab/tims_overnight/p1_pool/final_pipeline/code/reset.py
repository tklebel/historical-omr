"""FROZEN copy of scripts/reset.py. Voice-block reset (P7 rcsolver mode "cursor", no homr input): bars whose voice blocks are shifted are rebuilt with no
duration change; files are re-serialised by ElementTree exactly as rcsolver writes them; unparsed files are copied unchanged.
Usage: reset.py <jobs.jsonl rows {src, dst}> <workers>"""
import json, sys, os
from pathlib import Path
from multiprocessing import Pool
import xml.etree.ElementTree as ET
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import xbar
import rcmodel as R


def reset_file(src, dst):
    dst = Path(dst); dst.parent.mkdir(parents=True, exist_ok=True)
    try:
        root, ms, Es = R.rc_line(src)
    except Exception:
        ms = None
    if ms is None:
        dst.write_bytes(Path(src).read_bytes()); return {"why": "unparsed", "changed": 0}
    changes = [i for i, M in enumerate(ms) if M.shifted()]
    if changes:
        xbar.rescale_part(ms, 1)
        for i in changes:
            xbar.rebuild_measure(ms[i], {})
    ET.ElementTree(root).write(str(dst), encoding="unicode", xml_declaration=True)
    return {"why": "ok", "changed": len(changes)}


def one(j):
    try:
        r = reset_file(j["src"], j["dst"])
    except Exception as e:
        Path(j["dst"]).write_bytes(Path(j["src"]).read_bytes()); r = {"why": "error " + repr(e)[:100], "changed": 0}
    r.update(src=j["src"], dst=j["dst"]); return r


if __name__ == "__main__":
    jobs = [json.loads(l) for l in open(sys.argv[1])]
    with Pool(int(sys.argv[2])) as p:
        res = p.map(one, jobs, chunksize=16)
    out = sys.argv[1].replace(".jsonl", ".done.jsonl")
    with open(out, "w") as f:
        for r in res: f.write(json.dumps(r) + "\n")
    from collections import Counter
    print("DONE", len(res), Counter(r["why"].split()[0] for r in res), "files changed", sum(r["changed"] > 0 for r in res))
