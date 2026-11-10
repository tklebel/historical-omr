"""Hand-readable evidence for candidate versions: title, composer, parts, bars, key signature, first 10 pitches (midi of the highest-note stream), against the eval answer's own first pitches.
usage: evidence.py  (reads out/candidates.tsv and out/loose.tsv, writes out/evidence.tsv and prints it)"""
import csv, io, json, os, sys, zipfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
RAWD = Path(os.environ.get("RENDER_RAW", ROOT / "ops/arrangement_probe/out/raw"))
os.environ["RENDER_RAW"] = str(RAWD)
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT / "train"))
import render_lines as RL
import music21
OUT = Path(__file__).resolve().parent / "out"
WORKS = {"brahms_wiegenlied_op49_4": ["openscore-lieder-camera:Wiegenlied", "openscore-lieder-camera:Fünf Lieder, Op.49", "openscore-lieder-camera:5 Lieder, Op.49"],
         "schubert_ave_maria_d839": ["olimpic:6389103"], "saint_saens_danse_macabre": ["collabscore:"], "beach_year_spring": ["openscore-lieder-camera:3 Browning"],
         "barnby_beggar_maid": ["openscore-lieder-camera:The Beggar"]}


def facts(xml: bytes):
    s = music21.converter.parse(xml.decode("utf8", "ignore") if False else xml, format="musicxml")
    p = s.parts[0]
    ks = p.flatten().getElementsByClass("KeySignature")
    k = ks[0].sharps if len(ks) else None
    ts = p.flatten().getElementsByClass("TimeSignature")
    notes = [n for n in p.flatten().notes][:12]
    midi = [(n.pitches[-1].midi) for n in notes][:10]
    return {"parts": len(s.parts), "bars": len(p.getElementsByClass("Measure")), "key_sharps": k, "time": ts[0].ratioString if len(ts) else None, "first_midi": midi}


def main():
    rows = []
    for fn in ("candidates.tsv", "loose.tsv"):
        for l in open(OUT / fn):
            c = l.rstrip("\n").split("\t")
            if fn == "candidates.tsv":
                if c[0] == "work": continue
                rows.append((c[0], c[5], c[7], c[13]))
            else:
                rows.append((c[0], c[2], c[4], c[8]))
    pick = {}
    for w, t, comp, mxl in rows:
        for name, pre in WORKS.items():
            if any(w.startswith(p) for p in pre) and ("Danse" in t or name != "saint_saens_danse_macabre"):
                pick[(name, mxl)] = (w, t, comp)
    RL.extract([{"mxl": m} for _, m in pick])
    res = []
    for (name, mxl), (w, t, comp) in sorted(pick.items()):
        f = facts(RL.read_mxl(RAWD / mxl))
        res.append({"work": name, "pdmx_title": t, "pdmx_composer": comp[:30], "mxl": mxl[-14:], **f})
    ev = {"brahms_wiegenlied_op49_4": ROOT / "data/eval/openscore-lieder-camera/gt/p063.musicxml", "schubert_ave_maria_d839": ROOT / "data/calibration/olimpic-scanned-calib/gt/o1188.musicxml",
          "beach_year_spring": ROOT / "data/eval/openscore-lieder-camera/gt/p048.musicxml", "barnby_beggar_maid": ROOT / "data/eval/openscore-lieder-camera/gt/p032.musicxml"}
    for k, p in ev.items():
        f = facts(p.read_bytes()); res.append({"work": k, "pdmx_title": "EVAL ANSWER " + p.name, "pdmx_composer": "", "mxl": "", **f})
    for r in res: print(json.dumps(r, ensure_ascii=False))
    (OUT / "evidence.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
main()
