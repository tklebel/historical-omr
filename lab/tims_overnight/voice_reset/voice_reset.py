"""Voice-block reset for LMX-decoded MusicXML (P7 E9/E13): in every bar, every voice block (the notes between <backup>s)
is placed at the bar start, i.e. mis-sized predicted <backup> durations are replaced by one net move back to the bar
start. Nothing else changes; bars whose blocks already start at the bar start, and files the bar model cannot parse,
are left as they are. Plain python 3 (xbar.py, rcmodel.py next to this file). Same output as rcsolver.py mode "cursor".
usage: voice_reset.py <in_dir> <out_dir> [workers]      (every <in_dir>/*.musicxml -> <out_dir>/<same name>)"""
import json, sys
import xml.etree.ElementTree as ET
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import xbar  # noqa: E402
import rcmodel as R  # noqa: E402


def reset_file(src, dst):
    root, ms, Es = R.rc_line(src)
    if ms is None:
        Path(dst).write_bytes(Path(src).read_bytes())
        return {"file": Path(src).name, "status": "unparsed", "bars_reset": 0}
    todo = [M for M in ms if M.shifted()]
    ok = True
    if todo:
        xbar.rescale_part(ms, 1)
        for M in todo:
            ok &= xbar.rebuild_measure(M, {})
    ET.ElementTree(root).write(dst, encoding="unicode", xml_declaration=True)
    return {"file": Path(src).name, "status": "ok" if ok else "write_failed", "bars_reset": len(todo)}


def _one(a):
    return reset_file(*a)


if __name__ == "__main__":
    src, out = Path(sys.argv[1]), Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    w = int(sys.argv[3]) if len(sys.argv) > 3 else 16
    files = sorted(src.glob("*.musicxml"))
    with Pool(w) as pool:
        res = pool.map(_one, [(f, out / f.name) for f in files], chunksize=8)
    with open(out / "voice_reset.jsonl", "w") as f:
        for r in res:
            f.write(json.dumps(r) + "\n")
    print(len(res), "files;", sum(r["bars_reset"] for r in res), "bars reset;", sum(r["status"] == "unparsed" for r in res), "unparsed")
