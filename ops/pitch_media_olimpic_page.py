"""OLiMPiC scanned tuning page example: the tuning lines of one page (source_filename samples/<song>/p<k>-s<j>) concatenated in system order, as one score each for truth, homr 0.7.1 and ours
(avgB beam8rerank + voice reset, start 0). Output docs/pitch_media/olimpic_page_<song>_p<k>/. Needs docs/pitch_media/_work/{o*.ours.musicxml}: made here with voice_reset. usage: .venv/bin/python ops/pitch_media_olimpic_page.py samples/6404150/p8"""
import copy, json, re, shutil, subprocess, sys
import xml.etree.ElementTree as ET
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "lab/tims_overnight/voice_reset")); sys.path.insert(0, str(ROOT / "ops"))
import verovio, voice_reset
from PIL import Image
from demo_page import score_lines
page = sys.argv[1]; song, pk = page.split("/")[1:]
OUT = ROOT / f"docs/pitch_media/olimpic_page_{song}_{pk}"; OUT.mkdir(parents=True, exist_ok=True); W = ROOT / "docs/pitch_media/_work/page"; W.mkdir(exist_ok=True)
rows = sorted((json.loads(l) for l in (ROOT / "data/eval/olimpic-scanned/manifest.jsonl").read_text().splitlines() if re.fullmatch(re.escape(page) + r"-s\d+", json.loads(l)["source_filename"])),
              key=lambda r: int(r["source_filename"].rsplit("-s", 1)[1]))
ids = [r["page_id"] for r in rows]; print(ids)
GT = Path("/data/nfs/datasets/historical-omr/calibration/olimpic-scanned-calib/gt")
src = {"truth": {i: GT / f"{i}.musicxml" for i in ids}, "homr": {i: ROOT / f"data/tmp_t37/out_homr/{i}.musicxml" for i in ids}, "ours": {}}
for i in ids:
    voice_reset.reset_file(ROOT / f"train/runs/hero1.mix50.s0.avgB.beam8rerank/pred/olimpic-scanned.tuning/{i}.musicxml", W / f"{i}.ours.musicxml"); src["ours"][i] = W / f"{i}.ours.musicxml"

def concat(files, dst):
    trees = [ET.parse(f).getroot() for f in files]; base = trees[0]; part = base.find("part")
    sizes = [len(t.find("part").findall("measure")) for t in trees]   # before the first tree grows
    for t in trees[1:]:
        for m in t.find("part").findall("measure"): part.append(copy.deepcopy(m))
    ms = part.findall("measure")
    for c in [sum(sizes[:k]) for k in range(1, len(sizes))]: ms[c].insert(0, ET.Element("print", {"new-system": "yes"}))
    for i, m in enumerate(ms): m.set("number", str(i + 1))
    ET.ElementTree(base).write(dst, encoding="unicode", xml_declaration=True)

for w in ("truth", "homr", "ours"): concat([src[w][i] for i in ids], OUT / f"{w}.musicxml")
imgs = [Image.open(r["image"]).convert("L") for r in rows]; Wd = max(i.width for i in imgs)
canvas = Image.new("L", (Wd, sum(i.height for i in imgs) + 20 * (len(imgs) - 1)), 255); y = 0
for i in imgs: canvas.paste(i, (0, y)); y += i.height + 20
canvas.save(OUT / "scan.png", optimize=True)
for w in ("truth", "homr", "ours"):
    tk = verovio.toolkit(); verovio.enableLog(verovio.LOG_OFF)
    tk.setOptions({"pageWidth": 2400, "pageHeight": 2000, "adjustPageHeight": True, "scale": 45, "header": "none", "footer": "none", "breaks": "encoded"})
    assert tk.loadData((OUT / f"{w}.musicxml").read_text()), w
    for p in range(1, tk.getPageCount() + 1): (OUT / f"{w}{'' if p == 1 else '_p' + str(p)}.svg").write_text(tk.renderToSVG(p))
subprocess.run([str(ROOT / ".venv-audio/bin/python"), str(ROOT / "ops/demo_play.py"), *(str(OUT / f"{w}.musicxml") for w in ("truth", "homr", "ours")), "--out", str(OUT / "_audio"), "--mp3"], check=True)
for w in ("truth", "homr", "ours"):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(next((OUT / "_audio").glob(f"*{w}.mp3"))), "-t", "60", "-b:a", "96k", str(OUT / f"{w}.mp3")], check=True)
shutil.rmtree(OUT / "_audio")
H = {p["page_id"]: p for p in json.load(open(ROOT / "data/eval/results/homr-0.7.1/olimpic-scanned.tuning.json"))["pages"]}
O = {p["page_id"]: p for p in json.load(open(ROOT / "data/eval/results/hero1.mix50.s0.avgB.beam8rerank.vreset/olimpic-scanned.tuning.json"))["pages"]}
lines = [{"line_id": i, "system": r["source_filename"].rsplit("-", 1)[1], "truth_symbols": H[i]["gt_numsyms"], "homr_edits": H[i]["ed"], "ours_edits": O[i]["ed"]} for i, r in zip(ids, rows)]
n = sum(l["truth_symbols"] for l in lines); he = sum(l["homr_edits"] for l in lines); oe = sum(l["ours_edits"] for l in lines)
json.dump({"example": OUT.name, "set": "olimpic-scanned tuning", "page": page, "licence": "CC BY-SA 4.0 (OLiMPiC, UFAL Charles University)", "lines_in_page_order": lines,
           "summed": {"truth_symbols": n, "homr_edits": he, "homr_ned": he / n, "ours_edits": oe, "ours_ned": oe / n},
           "ours": "hero1.mix50.s0.avgB.beam8rerank + voice reset (harness result file data/eval/results/hero1.mix50.s0.avgB.beam8rerank.vreset); homr 0.7.1 (data/eval/results/homr-0.7.1); per-line numbers are the harness's, the summed NED is the sum of edits over the sum of symbols",
           "note": "only the systems of this page that are in the tuning set are included (the others of the page are in other tiers); no source page image is in the OLiMPiC data, scan.png stacks the line crops; audio capped at 60 s"}, open(OUT / "numbers.json", "w"), indent=1)
print(lines, he, oe, n)
