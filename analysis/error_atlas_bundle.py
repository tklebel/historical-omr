"""One self-contained HTML of the error atlas: page, data, scans and the Verovio engraver in a single file, no network, no data folders.

usage: python analysis/error_atlas_bundle.py SITE_DATA_DIR VEROVIO_JS OUT.html [--scale 0.75] [--quality 50]

SITE_DATA_DIR is the data folder written by analysis/error_atlas_site.py (summary.js + chunk_*.js) for ONE set. Only OLiMPiC may go into
git (the SMB dev2 scans and scores are CC BY-NC, research use only). The scans are re-encoded as grey WebP (scale, quality); every data
file is gzipped and stored base64 in a <script type="application/octet-stream"> block that the page inflates on demand
(DecompressionStream: Chrome/Edge 80+, Firefox 113+, Safari 16.4+). Verovio 6.3.0 (LGPL-3.0) is inlined unchanged. Google Fonts is
dropped (the page falls back to system fonts).
"""
import base64
import gzip
import io
import json
import re
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
CDN = '<script src="https://cdn.jsdelivr.net/npm/verovio@6.3.0/dist/verovio-toolkit-wasm.js"></script>'
FONTS = re.compile(r'<link rel="stylesheet" href="https://fonts\.googleapis\.com[^>]*>\n?')

LOADER = r'''
// self-contained build: every data file is embedded below as gzip+base64 and inflated on demand
async function inflateBlob(name) {
  const el = document.getElementById("blob-" + name);
  if (!el) throw new Error("not embedded: " + name);
  const bin = Uint8Array.from(atob(el.textContent.trim()), c => c.charCodeAt(0));
  return await new Response(new Blob([bin]).stream().pipeThrough(new DecompressionStream("gzip"))).text();
}
function loadScript(src) {
  return inflateBlob(src.split("/").pop()).then(t => { const s = document.createElement("script"); s.textContent = t; document.head.appendChild(s); });
}
'''


def webp(data_uri, scale, quality):
    raw = base64.b64decode(data_uri.split(",", 1)[1])
    im = Image.open(io.BytesIO(raw)).convert("L")
    if scale != 1:
        im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.LANCZOS)
    out = io.BytesIO()
    im.save(out, "WEBP", quality=quality, method=6)
    return "data:image/webp;base64," + base64.b64encode(out.getvalue()).decode()


def main():
    args = sys.argv[1:]
    opt = {"--scale": "0.75", "--quality": "50"}
    for k in list(opt):
        if k in args:
            i = args.index(k); opt[k] = args[i + 1]; args = args[:i] + args[i + 2:]
    data, vrv, out = Path(args[0]), Path(args[1]), Path(args[2])
    scale, quality = float(opt["--scale"]), int(opt["--quality"])
    html = (ROOT / "analysis" / "error_atlas_tool.html").read_text()
    assert CDN in html, "Verovio script tag not found"
    js = vrv.read_text()
    assert "</script" not in js.lower()
    html = FONTS.sub("", html)
    blobs = []
    for f in sorted(data.glob("*.js")):
        t = f.read_text()
        if f.name.startswith("chunk_"):
            d = json.loads(t[t.index("(") + 1: t.rindex(")")])
            for line in d["lines"]:
                if line.get("img"):
                    line["img"] = webp(line["img"], scale, quality)
            t = "ATLAS_CHUNK(" + json.dumps(d, separators=(",", ":")) + ");"
        b = base64.b64encode(gzip.compress(t.encode(), 9)).decode()
        blobs.append(f'<script type="application/octet-stream" id="blob-{f.name}">{b}</script>')
        print(f.name, len(t) // 1000, "kB ->", len(b) // 1000, "kB", flush=True)
    # one set only: the set switch shows the other set as not included
    html = html.replace('const SETS = {olimpic: {dir: "data_olimpic", label: "OLiMPiC tuning"}, smb: {dir: "data_smb", label: "SMB dev2"}};',
                        'const SETS = {olimpic: {dir: "data_olimpic", label: "OLiMPiC tuning"}};')
    html = html.replace('<button id="set-smb" aria-pressed="false">SMB dev2</button>',
                        '<button id="set-smb" aria-pressed="false" disabled title="SMB dev2 is not in this file: its scans and scores are CC BY-NC (research use only). Full atlas with SMB: lab NFS /data/nfs/datasets/historical-omr/shared/error_atlas_1130/">SMB dev2 (lab only)</button>')
    html = html.replace("function loadScript(src) { return new Promise((ok, bad) => { const s = document.createElement(\"script\"); s.src = src; s.onload = ok; s.onerror = () => { s.remove(); bad(new Error(\"could not load \" + src)); }; document.head.appendChild(s); }); }",
                        LOADER.strip())
    assert "inflateBlob" in html and "SMB dev2 (lab only)" in html and 'smb: {dir' not in html
    html = html.replace(CDN, "<script>\n" + js + "\n</script>\n" + "\n".join(blobs))
    html = html.replace("It needs internet access to cdn.jsdelivr.net.", "It is embedded in this file; try a current Chrome, Edge, Firefox or Safari.")
    html = re.sub(r'<link rel="preconnect"[^>]*>\n?', "", html)
    left = re.findall(r'(?:src|href)="https?://[^"]*"', html)
    assert not left, left
    out.write_text(html)
    print("wrote", out, round(out.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
