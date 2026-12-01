"""Archive pitch media: per page, engrave the voice-reset MusicXML with Verovio (SVG) and count bar-sum per decoded system.
usage (.venv): python ops/archive_media.py <work_dir> <page_id> <out_dir>   work_dir has systems.jsonl and pred_vr/<page_id>.musicxml"""
import json, sys
from pathlib import Path
sys.path.insert(0, "train")
import lmx_rewards as L
import barsum as B
import verovio

work, page, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3])
out.mkdir(parents=True, exist_ok=True)
rows = [json.loads(l) for l in (work / "systems.jsonl").read_text().splitlines()]
rows = [r for r in rows if r["key"].startswith(page + "#")]
ok = bars = 0
for r in rows:
    st = [s for s in B.bar_status(L.parse(L.strip_directions(r["lmx"].split()))) if s is not None]
    bars += len(st); ok += sum(s == "ok" for s in st)
verovio.enableLog(verovio.LOG_OFF)
tk = verovio.toolkit()
tk.setOptions({"pageWidth": 2100, "pageHeight": 20000, "adjustPageHeight": True, "header": "none", "footer": "none", "scale": 45, "breaks": "auto"})
tk.loadData((work / "pred_vr" / f"{page}.musicxml").read_text(errors="replace"))
(out / "ours.svg").write_text(tk.renderToSVG(1))
n_notes = sum(1 for _ in __import__("re").finditer(r"<note[ >]", (work / "pred_vr" / f"{page}.musicxml").read_text()))
print(json.dumps({"page": page, "systems": len(rows), "bars_checked": bars, "bars_ok": ok, "notes": n_notes, "svg_pages": tk.getPageCount()}))
