"""Pitch media for the homr-vs-ours comparison: per example scan.png, truth/homr/ours .svg and .mp3, numbers.json under docs/pitch_media/<id>/.
usage: .venv/bin/python ops/pitch_media.py   (CPU venv; audio is made by ops/demo_play.py in .venv-audio, called here). Examples are listed in EXAMPLES."""
import json, shutil, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "lab/tims_overnight/voice_reset")); sys.path.insert(0, str(ROOT / "ops"))
import verovio, cairosvg
import voice_reset
from demo_page import score_lines
OUT = ROOT / "docs/pitch_media"; WORK = OUT / "_work"
RES = ROOT / "data/eval/results"; OURS_RUN = ROOT / "train/runs/hero1.mix50.s0.avgB.beam8rerank/pred"
EXAMPLES = [  # id, eval set, page id, homr xml
    ("olimpic_o0049", "olimpic-scanned", "o0049", ROOT / "data/tmp_t37/out_homr/o0049.musicxml"),
    ("olimpic_o0383", "olimpic-scanned", "o0383", ROOT / "data/tmp_t37/out_homr/o0383.musicxml"),
    ("smb_scarlatti_L055K330", "smb-dev2", "smb__scarlatti__L055K330__L055K330_1-s0", WORK / "smbin/smb__scarlatti__L055K330__L055K330_1-s0.musicxml"),
]

def svg(xml, dst):
    tk = verovio.toolkit(); verovio.enableLog(verovio.LOG_OFF)
    tk.setOptions({"pageWidth": 2400, "pageHeight": 600, "adjustPageHeight": True, "scale": 45, "header": "none", "footer": "none", "breaks": "auto", "pageMarginTop": 30, "pageMarginBottom": 30})
    assert tk.loadData(Path(xml).read_text(errors="replace")), f"verovio cannot read {xml}"
    dst.write_text(tk.renderToSVG(1))

for ex, es, pid, homr in EXAMPLES:
    d = OUT / ex; d.mkdir(parents=True, exist_ok=True)
    man = {json.loads(l)["page_id"]: json.loads(l) for l in (ROOT / "data/eval" / es / "manifest.jsonl").read_text().splitlines()}[pid]
    gt = ROOT / "data/eval" / es / "gt" / f"{pid}.musicxml"
    if not gt.exists(): gt = Path("/data/nfs/datasets/historical-omr/calibration/olimpic-scanned-calib/gt") / f"{pid}.musicxml"
    shutil.copy(man["image"], d / "scan.png")
    voice_reset.reset_file(OURS_RUN / f"{es}.tuning/{pid}.musicxml", d / "ours.musicxml")
    shutil.copy(gt, d / "truth.musicxml"); shutil.copy(homr, d / "homr.musicxml")
    for w in ("truth", "homr", "ours"): svg(d / f"{w}.musicxml", d / f"{w}.svg")
    subprocess.run([str(ROOT / ".venv-audio/bin/python"), str(ROOT / "ops/demo_play.py"), *(str(d / f"{w}.musicxml") for w in ("truth", "homr", "ours")), "--out", str(d / "_audio"), "--mp3"], check=True)
    for w in ("truth", "homr", "ours"):
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(d / "_audio" / f"{ex}.{w}.mp3" if False else next((d / "_audio").glob(f"*{w}.mp3"))), "-t", "25", "-b:a", "96k", str(d / f"{w}.mp3")], check=True)
    shutil.rmtree(d / "_audio")
    sc = score_lines({w: (gt, d / f"{w}.musicxml") for w in ("homr", "ours")}, WORK / f"score_{ex}")
    num = {"example": ex, "set": es, "line_id": pid, "song": man.get("song"), "source_filename": man.get("source_filename"),
           "licence": "CC BY-SA 4.0 (OLiMPiC, UFAL Charles University)" if es.startswith("olimpic") else "CC-BY-NC-4.0 (SMB; recorded only, Ruggero 2026-12-01: licence ignored for a hackathon slide)",
           "truth_symbols": sc["homr"][1], "homr_0.7.1": {"edit_distance": sc["homr"][0], "omr_ned_line": sc["homr"][0] / sc["homr"][1]},
           "ours_full_stack": {"model": "hero1.mix50.s0.avgB.beam8rerank + voice reset", "edit_distance": sc["ours"][0], "omr_ned_line": sc["ours"][0] / sc["ours"][1]}}
    for name, f in (("homr_0.7.1", "homr-0.7.1/olimpic-scanned.tuning.json"), ("ours_full_stack", f"hero1.mix50.s0.avgB.beam8rerank.vreset/{es}.tuning.json")):
        if (RES / f).exists():
            p = {x["page_id"]: x for x in json.load(open(RES / f))["pages"]}.get(pid)
            if p: num[name]["harness_result_file"] = {"file": f, "ed": p["ed"], "gt_numsyms": p["gt_numsyms"], "errors": p["errors"]}
    gn = num["ours_full_stack"]["harness_result_file"]["gt_numsyms"]   # the harness symbol count (the musicdiff call returns another count); line OMR-NED = edit distance / harness symbol count
    num["truth_symbols"] = gn
    for k in ("homr_0.7.1", "ours_full_stack"): num[k]["omr_ned_line"] = num[k]["edit_distance"] / gn
    num["homr_0.7.1"]["source"] = "harness result file" if "harness_result_file" in num["homr_0.7.1"] else "same musicdiff call as the harness (ops/demo_page.py score_lines); homr 0.7.1 was never scored on SMB, so there is no result file"
    json.dump(num, open(d / "numbers.json", "w"), indent=1)
    print(ex, json.dumps({k: num[k] for k in ("homr_0.7.1", "ours_full_stack")}))
