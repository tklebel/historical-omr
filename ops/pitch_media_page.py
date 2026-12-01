"""Lieder dev page example (p008): homr alone (its own cutter and reader) vs homr cutter + our reader (hero1.mix50.s0 step 96k, beam 8 rerank, page level). Output docs/pitch_media/lieder_p008/.
Run after homr 0.7.1 has written docs/pitch_media/_work/lieder/p008.musicxml. usage: .venv/bin/python ops/pitch_media_page.py"""
import json, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent; sys.path.insert(0, str(ROOT / "ops"))
import verovio
from demo_page import score_lines
OUT = ROOT / "docs/pitch_media/lieder_p008"; OUT.mkdir(exist_ok=True); W = ROOT / "docs/pitch_media/_work/lieder"
pid = "p008"; es = "openscore-lieder-camera-dev"
gt = ROOT / "data/eval" / es / "gt" / f"{pid}.musicxml"
if not gt.exists(): gt = Path(json.loads(next(l for l in (ROOT / "data/eval" / es / "manifest.jsonl").read_text().splitlines() if json.loads(l)["page_id"] == pid))["gt"])
shutil.copy(W / "p008.png", OUT / "scan.png"); shutil.copy(gt, OUT / "truth.musicxml"); shutil.copy(W / "p008.musicxml", OUT / "homr.musicxml")
shutil.copy(ROOT / "data/tmp_pagereader_beam/hero1.mix50.s0.step96000.beam8rerank.pr" / es / "pred" / f"{pid}.musicxml", OUT / "ours.musicxml")
for w in ("truth", "homr", "ours"):
    tk = verovio.toolkit(); verovio.enableLog(verovio.LOG_OFF)
    tk.setOptions({"pageWidth": 2400, "pageHeight": 600, "adjustPageHeight": True, "scale": 45, "header": "none", "footer": "none", "breaks": "auto"})
    assert tk.loadData((OUT / f"{w}.musicxml").read_text(errors="replace"))
    (OUT / f"{w}.svg").write_text(tk.renderToSVG(1))   # first page of the engraving (first systems)
subprocess.run([str(ROOT / ".venv-audio/bin/python"), str(ROOT / "ops/demo_play.py"), *(str(OUT / f"{w}.musicxml") for w in ("truth", "homr", "ours")), "--out", str(OUT / "_audio"), "--mp3"], check=True)
for w in ("truth", "homr", "ours"):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(next((OUT / "_audio").glob(f"*{w}.mp3"))), "-t", "25", "-b:a", "96k", str(OUT / f"{w}.mp3")], check=True)
shutil.rmtree(OUT / "_audio")
sc = score_lines({w: (gt, OUT / f"{w}.musicxml") for w in ("homr", "ours")}, W / "score")
res = {p["page_id"]: p for p in json.load(open(ROOT / "data/eval/results/hero1.mix50.s0.step96000.beam8rerank.pr" / f"{es}.tuning.json"))["pages"]}[pid]
gn = res["gt_numsyms"]
num = {"example": "lieder_p008", "set": es, "page_id": pid, "source_filename": "IMSLP page, OpenScore Lieder camera set", "licence": "CC BY 4.0 (OpenScore Lieder)", "truth_symbols": gn,
       "homr_0.7.1_whole_page": {"edit_distance": sc["homr"][0], "omr_ned_page": sc["homr"][0] / gn, "source": "same musicdiff call as the harness (ops/demo_page.py score_lines); homr alone was never scored on this set, so there is no result file"},
       "ours_homr_cutter_plus_our_reader": {"model": "hero1.mix50.s0.step96000.beam8rerank.pr (no voice reset)", "edit_distance": res["ed"], "omr_ned_page": res["ed"] / gn, "result_file": f"data/eval/results/hero1.mix50.s0.step96000.beam8rerank.pr/{es}.tuning.json", "errors": res["errors"],
                                          "check_edit_distance_same_call": sc["ours"][0]},
       "note": "audio is the first 25 s of the page; the svg is the first engraved page of the MusicXML"}
json.dump(num, open(OUT / "numbers.json", "w"), indent=1); print(json.dumps(num)[:900])
