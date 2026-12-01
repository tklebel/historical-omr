"""Re-render every MusicXML in docs/pitch_media/<example>/ to a tight SVG (page size adjusted to the content, small margins). Same file names as before. usage: .venv/bin/python ops/pitch_media_svg.py"""
import verovio
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent / "docs/pitch_media"
verovio.enableLog(verovio.LOG_OFF)
for xml in sorted(ROOT.glob("*/*.musicxml")):
    if xml.parent.name.startswith("_"): continue
    tk = verovio.toolkit()
    tk.setOptions({"pageWidth": 2400, "pageHeight": 3000, "adjustPageHeight": True, "adjustPageWidth": True, "scale": 45, "header": "none", "footer": "none",
                   "breaks": "encoded" if "page" in xml.parent.name else "auto", "pageMarginTop": 20, "pageMarginBottom": 20, "pageMarginLeft": 20, "pageMarginRight": 20})
    assert tk.loadData(xml.read_text(errors="replace")), xml
    for old in xml.parent.glob(xml.stem + "_p*.svg"): old.unlink()
    for p in range(1, tk.getPageCount() + 1):
        (xml.parent / (xml.stem + (".svg" if p == 1 else f"_p{p}.svg"))).write_text(tk.renderToSVG(p))
    print(xml.relative_to(ROOT), tk.getPageCount())
