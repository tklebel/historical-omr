"""Input audit for stage 1c: render N lines per mode exactly as the model gets them (pad, look, resize to height 256), plus the 5 longest.
usage: python train/render_audit.py <out_dir> [N]"""
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import train_smt as T  # noqa: E402

out, n = Path(sys.argv[1]), int(sys.argv[2]) if len(sys.argv) > 2 else 24
out.mkdir(parents=True, exist_ok=True)
rows = T.select("pdmx-piano-norm:1", 8000)
rng = np.random.default_rng(0)
pick = list(rng.choice(len(rows), n, replace=False)) + sorted(range(len(rows)), key=lambda i: -len(T.tokens(rows[i]["ekern"])))[:5]
for mode in ("none", "page", "page+text"):
    for k, i in enumerate(pick):
        np.random.seed(1000 + k)
        img = T.load_image(rows[i]["image"], T.STAFF_PAD["pdmx-piano-norm"], (mode, 1.0))
        cv2.imwrite(str(out / f"{mode.replace('+', '_')}_{k:02d}.png"), img)
        (out / f"target_{k:02d}.txt").write_text(rows[i]["id"] + "\n" + rows[i]["ekern"] + "\n")
print(len(pick), "lines x 3 modes ->", out)
