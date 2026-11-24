"""S4 pre-check (no GPU): image tokens the Qwen2.5-VL processor produces for tuning-dev lines at height H (OMR_SMT_HEIGHT), using the exact loader of train_smt.load_image.
usage: OMR_SMT_HEIGHT=512 python ops/s4_token_count.py [n lines]  -> prints widths, grid and image-token quantiles, and whether any line was shrunk by max_pixels."""
import os, sys, json
from pathlib import Path
import numpy as np
sys.path.insert(0, "."); sys.path.insert(0, "train")
from PIL import Image
from transformers import AutoProcessor
import train_smt
n = int(sys.argv[1]) if len(sys.argv) > 1 else 1396
P = sorted(Path("/data/nfs/.cache/hub/models--Qwen--Qwen2.5-VL-7B-Instruct/snapshots").glob("*"))[0]
proc = AutoProcessor.from_pretrained(str(P))
ip = proc.image_processor
rows = [r for r in map(json.loads, open("data/eval/olimpic-scanned/manifest.jsonl")) if r["tier"] == "tuning"][:n]   # the manifest file itself, no harness import
toks, widths, shrunk = [], [], 0
for r in rows:
    a = train_smt.load_image(Path(r["image"]))            # the loader both models use (height HEIGHT)
    im = Image.fromarray(a if a.ndim == 2 else a[..., 0]).convert("RGB")
    out = ip(images=[im], return_tensors="pt")
    t, h, w = out["image_grid_thw"][0].tolist()
    toks.append(t * h * w // 4); widths.append(im.size[0])
    if im.size[0] * im.size[1] > ip.max_pixels: shrunk += 1
toks, widths = np.array(toks), np.array(widths)
print(f"HEIGHT {train_smt.HEIGHT}; lines {len(rows)}; max_pixels {ip.max_pixels}; lines over max_pixels (would be shrunk): {shrunk}")
print("image width px  p10/50/90/99/max:", [int(np.percentile(widths, q)) for q in (10, 50, 90, 99)], int(widths.max()))
print("image tokens    p10/50/90/99/max:", [int(np.percentile(toks, q)) for q in (10, 50, 90, 99)], int(toks.max()))
