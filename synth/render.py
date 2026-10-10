"""Render a score file to page images with Verovio (SVG) + CairoSVG (raster)."""
import io
from pathlib import Path

import verovio
from PIL import Image


def render_pages(score_path: str | Path, width_px: int = 1500, options: dict | None = None) -> list[Image.Image]:
    tk = verovio.toolkit()
    tk.setOptions({"pageWidth": 2100, "pageHeight": 2970, "scale": 40, "adjustPageHeight": False,
                   "footer": "none", "header": "none", **(options or {})})
    if not tk.loadFile(str(score_path)):
        raise ValueError(f"verovio could not load {score_path}")
    import cairosvg
    pages = []
    for i in range(1, tk.getPageCount() + 1):
        png = cairosvg.svg2png(bytestring=tk.renderToSVG(i).encode(), output_width=width_px, background_color="white")
        pages.append(Image.open(io.BytesIO(png)).convert("L"))
    return pages
