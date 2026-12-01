"""Small example panels for the docs page: one system each, scan crop above, the model's reading (Verovio) below. usage: make_examples.py <out_dir>"""
import io, sys
from pathlib import Path
import verovio, cairosvg
from PIL import Image, ImageDraw, ImageFont
out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); WIDTH = 1300
A = Path("/data/nfs/tklebel/10-one-off-analysis/mahler-wunderhorn-omr"); B = Path("/data/scratch/tklebel/arche_mahler")
N = "hero1.mix50.s0.avgB.beam8rerank"; P = N + ".pianocrop"
EX = [  # name, scan crop, reading, caption
 ("good_sym5_p08_s1", B / "work/crops_piano/N_V_31_08_0.png", B / f"out/{P}/systems_xml/N_V_31_08_0.musicxml", "Symphony No. 5, two hands (973263), page 08, system 1"),
 ("good_sym10_p11_s1", B / "work/crops_piano/N_X_31_11_0.png", B / f"out/{P}/systems_xml/N_X_31_11_0.musicxml", "Adagio of Symphony No. 10, four hands (981721), page 11, system 1"),
 ("good_lied_p10_s3", B / "work/crops_piano/N_LE_31_10_2.png", B / f"out/{P}/systems_xml/N_LE_31_10_2.musicxml", "Das Lied von der Erde, two hands (969551), page 10, system 3"),
 ("good_wunderhorn_p10_s1_pianocrop", A / "work/crops_piano/N_Wu_7-12h_32_10_0.png", A / f"out/{P}/systems_xml/N_Wu_7-12h_32_10_0.musicxml", "Wunderhorn (980672), page 10, system 1, piano staves only"),
 ("bad_wunderhorn_p10_s1_threestaff", A / "work/crops/N_Wu_7-12h_32_10_0.png", A / f"out/{N}/systems_xml/N_Wu_7-12h_32_10_0.musicxml", "Wunderhorn (980672), page 10, system 1, voice and piano in one crop"),
 ("bad_sym10_p12_s2_fourstaves", B / "work/crops_piano/N_X_31_12_1.png", B / f"out/{P}/systems_xml/N_X_31_12_1.musicxml", "Adagio of Symphony No. 10, four hands (981721), page 12, system 2: both players on one system"),
 ("bad_wunderhorn_p16_s3_slur", A / "work/crops_piano/N_Wu_7-12h_32_16_2.png", A / f"out/{P}/systems_xml/N_Wu_7-12h_32_16_2.musicxml", "Wunderhorn (980672), page 16, system 3, piano staves only"),
 ("bad_lied_p100_s3_singlestaff", B / "work/crops_piano/N_LE_31_100_2.png", B / f"out/{P}/systems_xml/N_LE_31_100_2.musicxml", "Das Lied von der Erde, two hands (969551), page 100, system 3: a lone staff"),
]
font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
tk = verovio.toolkit()
tk.setOptions({"pageWidth": 2100, "pageHeight": 2000, "adjustPageHeight": True, "breaks": "none", "scale": 38, "header": "none", "footer": "none", "pageMarginTop": 20, "pageMarginBottom": 20, "pageMarginLeft": 20, "pageMarginRight": 20})
def bar(t, c):
    b = Image.new("RGB", (WIDTH, 34), c); ImageDraw.Draw(b).text((10, 5), t, fill="white", font=font); return b
for name, crop, xml, cap in EX:
    c = Image.open(crop).convert("RGB"); c = c.resize((WIDTH, round(c.height * WIDTH / c.width)))
    tk.loadData(xml.read_text()); e = Image.open(io.BytesIO(cairosvg.svg2png(bytestring=tk.renderToSVG(1).encode(), background_color="white", output_width=WIDTH))).convert("RGB")
    tiles = [bar("scan: " + cap, (40, 40, 40)), c, bar("model reading", (20, 90, 40)), e]
    sheet = Image.new("RGB", (WIDTH, sum(t.height for t in tiles)), "white"); y = 0
    for t in tiles: sheet.paste(t, (0, y)); y += t.height
    sheet.save(out / f"{name}.jpg", quality=78, optimize=True); print(name, sheet.size, (out / f"{name}.jpg").stat().st_size)
