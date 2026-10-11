"""Run Audiveris on page images as Legato 2 (arXiv 2607.05769, Appendix B) describes, for issue #17.

Per page: treat the raster as 72 DPI and scale it by min(300/72, sqrt(20e6 / (w*h))) with Lanczos (no other cleanup),
tag the effective DPI, run `Audiveris -batch -transcribe -export` on it alone. Audiveris splits a page into
"movements" where a system starts indented; the movement files are joined in order into one MusicXML page (part k of
each movement appended to part k; a movement with more parts adds them as new parts). OCR (lyrics, titles, text) uses Tesseract with "eng", Audiveris's default language, from
tesseract-ocr/tessdata (data/tools/audiveris-5.9.0/tessdata); a page whose log does not show it loaded fails the run.
Pages run in parallel, one JVM each, at the shipped heap (-Xmx8G). Resumable: a page with an output or a
recorded failure is skipped.

usage: python eval/run_audiveris.py <audiveris launcher> <out_dir> <image> [<image> ...]
  -> <out_dir>/<page>.musicxml per page that produced MusicXML, <out_dir>/runs.jsonl one row per page.
       python eval/run_audiveris.py --rejoin <run_dir> <out_dir>
  -> re-joins the movement files kept in <run_dir>/work/<page>/ into <out_dir>/<page>.musicxml (no OCR rerun).
"""
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import zipfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image

SRC_DPI, TARGET_DPI, MAX_PIXELS = 72, 300, 20_000_000
PAGE_TIMEOUT_S = 900
WORKERS = 16
TESSDATA = Path(__file__).resolve().parent.parent / "data" / "tools" / "audiveris-5.9.0" / "tessdata"
OCR_LANGS = "eng"


def upscale(src: Path, dst: Path) -> dict:
    im = Image.open(src).convert("RGB")
    w, h = im.size
    factor = min(TARGET_DPI / SRC_DPI, math.sqrt(MAX_PIXELS / (w * h)))
    big = im.resize((math.floor(w * factor), math.floor(h * factor)), Image.LANCZOS)  # floor: Audiveris refuses 20,000,001 px
    dpi = round(SRC_DPI * factor)
    big.save(dst, dpi=(dpi, dpi))
    return {"size": big.size, "dpi": dpi}


def _score_xml(mxl: Path) -> ET.Element:
    with zipfile.ZipFile(mxl) as z:
        rootfile = ET.fromstring(z.read("META-INF/container.xml")).find(".//{*}rootfile").get("full-path")
        return ET.fromstring(z.read(rootfile))


def join_movements(mxls: list[Path], out: Path):
    """Join on the XML itself, so Audiveris's notation is not rewritten by a converter."""
    movements = sorted(mxls, key=lambda m: int(m.name.split(".mvt")[1].split(".")[0]) if ".mvt" in m.name else 0)
    score = _score_xml(movements[0])
    parts, part_list = score.findall("part"), score.find("part-list")
    done = _pad(parts, max(len(p.findall("measure")) for p in parts))
    for n, m in enumerate(movements[1:], start=2):
        other = _score_xml(m)
        for k, part in enumerate(other.findall("part")):
            if k >= len(parts):   # more parts than so far: add the part under a fresh id, empty until this movement
                new_id = f"{part.get('id')}_mvt{n}"
                sp = other.find(f"part-list/score-part[@id='{part.get('id')}']")
                sp.set("id", new_id)
                part_list.append(sp)
                parts.append(ET.SubElement(score, "part", id=new_id))
                _pad([parts[k]], done)
            for i, measure in enumerate(part.findall("measure")):
                measure.set("number", str(done + i + 1))
                parts[k].append(measure)
        # a part absent from this movement (or shorter in it) gets empty measures, so all parts stay the same length
        done = _pad(parts, max(len(p.findall("measure")) for p in parts))
    ET.ElementTree(score).write(out, encoding="utf-8", xml_declaration=True)


def _pad(parts: list, length: int) -> int:
    for p in parts:
        for i in range(len(p.findall("measure")), length):
            ET.SubElement(p, "measure", number=str(i + 1))
    return length


def run_page(launcher: str, image: Path, out_dir: Path) -> dict:
    page = image.stem
    work = out_dir / "work" / page
    shutil.rmtree(work, ignore_errors=True)
    work.mkdir(parents=True)
    prep = upscale(image, work / f"{page}.png")
    t0 = time.time()
    try:
        r = subprocess.run([launcher, "-batch", "-transcribe", "-export", "-output", str(work), "--", str(work / f"{page}.png")],
                           capture_output=True, text=True, timeout=PAGE_TIMEOUT_S,
                           env={**os.environ, "TESSDATA_PREFIX": str(TESSDATA)})
        rc, tail = r.returncode, (r.stdout + r.stderr)[-2000:]
        langs = re.search(r"Installed OCR languages: (\S+)", r.stdout + r.stderr)
        if not langs or langs.group(1) != OCR_LANGS:
            raise RuntimeError(f"{page}: OCR languages {langs and langs.group(1)!r}, expected {OCR_LANGS!r}")
    except subprocess.TimeoutExpired:
        rc, tail = "timeout", ""
    mxls = sorted(work.rglob("*.mxl"))
    row = {"page": page, "image": str(image), **prep, "rc": rc, "seconds": round(time.time() - t0, 1),
           "mxl_files": [m.name for m in mxls]}
    log_text = "".join(p.read_text(errors="replace") for p in work.glob("*.log"))
    cause = re.findall(r"Caused by: ([\w.$]+)", log_text) or (["no score created"] if "Created scores: []" in log_text else [])
    if cause:
        row["audiveris_error"] = cause[-1]
    if mxls:
        join_movements(mxls, out_dir / f"{page}.musicxml")
    else:
        row["log_tail"] = tail
    for big in [work / f"{page}.png", *work.glob("*.omr")]:   # 20 MP copies and book files: ~30 MB a page
        big.unlink(missing_ok=True)
    return row


def rejoin(run_dir: Path, out_dir: Path):
    if out_dir.exists():
        sys.exit(f"{out_dir} exists; refusing to overwrite")
    tmp = out_dir.with_name(out_dir.name + ".partial")
    tmp.mkdir(parents=True, exist_ok=True)
    for work in sorted((run_dir / "work").iterdir()):
        mxls = sorted(work.glob("*.mxl"))
        if mxls:
            join_movements(mxls, tmp / f"{work.name}.musicxml")
    tmp.rename(out_dir)


def main():
    if sys.argv[1] == "--rejoin":
        return rejoin(Path(sys.argv[2]), Path(sys.argv[3]))
    launcher, out_dir, images = sys.argv[1], Path(sys.argv[2]), [Path(p) for p in sys.argv[3:]]
    if not (TESSDATA / f"{OCR_LANGS}.traineddata").is_file():
        sys.exit(f"missing {TESSDATA / OCR_LANGS}.traineddata (python ops/get_tool.py, see STATE)")
    out_dir.mkdir(parents=True, exist_ok=True)
    log = out_dir / "runs.jsonl"
    done = {json.loads(l)["page"] for l in log.read_text().splitlines()} if log.exists() else set()
    todo = [i for i in images if i.stem not in done]
    print(f"{len(images)} pages, {len(done)} already done, {len(todo)} to run", flush=True)
    with ThreadPoolExecutor(WORKERS) as pool, open(log, "a") as f:
        for row in pool.map(lambda i: run_page(launcher, i, out_dir), todo):
            f.write(json.dumps(row) + "\n")
            f.flush()
            print(row["page"], row["rc"], row["seconds"], row["mxl_files"][:2], flush=True)


if __name__ == "__main__":
    main()
