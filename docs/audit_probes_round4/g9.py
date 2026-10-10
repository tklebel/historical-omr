import os, sys, json, tempfile, importlib, shutil
from pathlib import Path
T = sys.argv[1]; sys.path.insert(0, T); os.chdir(T)
import music21 as m21
def setup(extra_rows=lambda d, rows: rows):
    tmp = Path(tempfile.mkdtemp()); os.environ["OMR_DATA"] = str(tmp)
    import eval.harness as hm; hm = importlib.reload(hm)
    d = tmp / "eval" / "toy"; d.mkdir(parents=True)
    rows, gts = [], {}
    for i, w in enumerate(["bach/bwv66.6", "bach/bwv7.7", "bach/bwv10.7"]):
        s = m21.converter.parse(m21.corpus.getWork(w)); gt = d / f"g{i}.musicxml"
        s.write("musicxml", fp=str(gt), makeNotation=False); gts[i] = gt
        rows.append({"page_id": f"t{i}", "gt": str(gt), "archive": "A", "tier": "tuning"})
    rows = extra_rows(d, rows)
    (d / "manifest.jsonl").write_text("\n".join(json.dumps(r) for r in rows))
    return hm, tmp, d, rows, gts
def attempt(label, fn):
    try:
        r = fn(); print(f"{label}: ACCEPTED ned={r if not isinstance(r, dict) else r.get('omr_ned')}")
    except Exception as e:
        print(f"{label}: REFUSED {type(e).__name__}: {str(e)[:150]}")
# 1 unknown page id in tuning; ids from another tier
hm, tmp, d, rows, gts = setup()
attempt("1a unknown id 't9'", lambda: hm.score("m", "toy", "tuning", {"t0": gts[0], "t9": gts[1]}))
attempt("1b only subset of pages (rest crash->placeholder)", lambda: hm.score("m", "toy", "tuning", {"t0": gts[0]}))
# 2 page in two tiers
def two(variant):
    def f(d, rows):
        g = Path(rows[0]["gt"]); r = {"page_id": "s0", "archive": "A", "tier": "test"}
        if variant == "symlink":
            (d / "link.musicxml").symlink_to(g); r["gt"] = str(d / "link.musicxml")
        elif variant == "relpath":
            r["gt"] = os.path.relpath(g, T)
        elif variant == "comment":
            (d / "c.musicxml").write_text(g.read_text() + "\n<!-- x -->"); r["gt"] = str(d / "c.musicxml")
        elif variant == "crlf":
            (d / "c.musicxml").write_bytes(g.read_bytes().replace(b"\n", b"\r\n")); r["gt"] = str(d / "c.musicxml")
        elif variant == "date":
            (d / "c.musicxml").write_text(g.read_text().replace("<encoding-date>", "<encoding-date>1999-01-01</encoding-date><x>").replace("</encoding-date>", "", 1) if "<encoding-date>" in g.read_text() else g.read_text().replace("<work>", "<work><!--re-export-->", 1)); r["gt"] = str(d / "c.musicxml")
        elif variant == "mxl":
            s = m21.converter.parse(str(g)); s.write("mxl", fp=str(d / "c.mxl")); r["gt"] = str(d / "c.mxl")
        rows.append(r); return rows
    return f
for v in ["symlink", "relpath", "comment", "crlf", "date", "mxl"]:
    hm, tmp, d, rows, gts = setup(two(v))
    attempt(f"2 same page tuning+test via {v}", lambda: len(hm.load_manifest("toy", "tuning")))
# 3 GT with zero symbols variants
def zero(content, suffix=".musicxml"):
    def f(d, rows):
        p = d / f"z{suffix}"; p.write_text(content); rows[2]["gt"] = str(p); return rows
    return f
empty_mx = '<?xml version="1.0"?><score-partwise version="4.0"><part-list><score-part id="P1"><part-name>x</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes><divisions>1</divisions></attributes></measure></part></score-partwise>'
rest_mx = empty_mx.replace("</attributes>", "</attributes><note><rest/><duration>4</duration><type>whole</type></note>")
for lbl, c, sfx in [("whitespace-only", "   \n", ".musicxml"), ("musicxml no notes", empty_mx, ".musicxml"), ("musicxml one whole rest", rest_mx, ".musicxml"), ("kern only clef", "**kern\n*clefG2\n*-\n", ".krn")]:
    hm, tmp, d, rows, gts = setup(zero(c, sfx))
    preds = {"t0": gts[0], "t1": gts[1]}
    if sfx == ".krn":
        attempt(f"3 GT {lbl}", lambda: hm._score("m","toy","tuning",{},1,""))
    else:
        attempt(f"3 GT {lbl}", lambda: hm.score("m", "toy", "tuning", preds))
# 4 checkpoint: file vs directory holding it; touched extra file
hm, tmp, d, rows, gts = setup(lambda d, rows: rows + [{"page_id": "s0", "gt": str(d.parent / "s.musicxml"), "archive": "A", "tier": "test"}])
s = m21.converter.parse(m21.corpus.getWork("bach/bwv11.6")); s.write("musicxml", fp=str(d.parent / "s.musicxml"))
md = tmp / "model"; md.mkdir(); (md / "model.safetensors").write_bytes(b"W" * 1000); (md / "config.json").write_text("{}")
P = {"s0": d.parent / "s.musicxml"}
attempt("4a test via dir", lambda: hm.score("m", "toy", "test", P, checkpoint=md))
attempt("4b test via weights file inside same dir", lambda: hm.score("m", "toy", "test", P, checkpoint=md / "model.safetensors"))
(md / ".DS_Store").write_text("x")
attempt("4c same dir + junk file", lambda: hm.score("m", "toy", "test", P, checkpoint=md))
shutil.copy(md / "model.safetensors", tmp / "copy.bin")
attempt("4d copy of weights under new name", lambda: hm.score("m", "toy", "test", P, checkpoint=tmp / "copy.bin"))
print("ledger scored rows:", sum(1 for r in hm._read_ledger("test") if r["event"] == "scored"))
# 5 paired bootstrap across eval sets / harness hashes
mk = lambda es, hh, v: {"eval_set": es, "harness_hash": hh, "omr_ned": v, "pages": [{"page_id": f"p{i}", "ed": int(v*100), "numsyms": 100} for i in range(30)]}
attempt("5a paired across different eval sets", lambda: hm.paired_bootstrap(mk("setA", "h1", 0.1), mk("setB", "h1", 0.3)))
attempt("5b paired across different harness hashes", lambda: hm.paired_bootstrap(mk("setA", "h1", 0.1), mk("setA", "h2", 0.3)))
