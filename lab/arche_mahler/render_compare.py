"""Per page: every system's piano crop with the model's reading (Verovio) below. usage: render3.py <W> <N> <out_dir>"""
import io, json, sys
from pathlib import Path
import verovio, cairosvg
from PIL import Image, ImageDraw, ImageFont
W, N, out = Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]); out.mkdir(parents=True, exist_ok=True); WIDTH = 2000
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 30)
tk = verovio.toolkit()
tk.setOptions({"pageWidth": 2100, "pageHeight": 2000, "adjustPageHeight": True, "breaks": "none", "scale": 38, "header": "none", "footer": "none", "pageMarginTop": 20, "pageMarginBottom": 20, "pageMarginLeft": 20, "pageMarginRight": 20})
def bar(t, c):
    b = Image.new("RGB", (WIDTH, 52), c); ImageDraw.Draw(b).text((14, 8), t, fill="white", font=font); return b
man = {json.loads(l)["page_id"]: json.loads(l) for l in open(W / "work/manifest.jsonl")}
for pid, p in json.load(open(W / "work/systems.piano.json")).items():
    tiles = []
    for k in range(len(p["systems"])):
        c = Image.open(W / "work/crops_piano" / f"{pid}_{k}.png").convert("RGB"); c = c.resize((WIDTH, round(c.height * WIDTH / c.width)))
        x = W / "out" / N / "systems_xml" / f"{pid}_{k}.musicxml"
        if x.exists():
            tk.loadData(x.read_text()); e = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=tk.renderToSVG(1).encode(), background_color="white", output_width=WIDTH))).convert("RGB")
        else: e = Image.new("RGB", (WIDTH, 80), "white")
        tiles += [bar(f"set {man[pid]['set']}  {pid}  system {k + 1}: scan", (40, 40, 40)), c, bar(f"system {k + 1}: model reading", (20, 90, 40)), e]
    for n in range(0, len(tiles), 12):   # three systems per image
        part = tiles[n:n + 12]; sheet = Image.new("RGB", (WIDTH, sum(t.height for t in part)), "white"); y = 0
        for t in part: sheet.paste(t, (0, y)); y += t.height
        sheet.save(out / f"{pid}.part{n // 12 + 1}.png")
    print(pid, len(p["systems"]), "systems", flush=True)
