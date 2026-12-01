"""Legato 2 system detector as a page cutter (.venv-seg: ultralytics, opencv).

Reads a manifest (jsonl with page_id, image), runs the released Legato 2 YOLOv8 system detector
(segmenter.pt of huggingface.co/guang-yang/legato-2, AGPL-3.0; defaults of the Legato pipeline: conf 0.7, imgsz 640)
and writes systems.json in the format of ops/page_reader.py find: {page_id: {"status", "systems": [{"box","n_staves","unit"}]}}.
The reader's decode and join then run unchanged. "unit" (staff-line spacing, pixels) is estimated from the row profile
inside the box because the page reader needs it for crop margins; n_staves is not known to the detector (null).

  python ops/legato_cutter.py MANIFEST OUT.json [--weights segmenter.pt] [--conf 0.7] [--imgsz 640] [--device cpu|cuda:0]
Resumable: pages already in OUT are kept. A per-page time (seconds, detector only) is stored under "sec".
"""
import argparse
import json
import os
import time
from pathlib import Path

import cv2
import numpy as np


def estimate_unit(gray_crop):
    """Staff-line spacing from the autocorrelation of the dark-pixel row profile (lags 4..60 px); falls back to height/11."""
    prof = (gray_crop < 128).sum(axis=1).astype(float)
    prof -= prof.mean()
    if len(prof) < 70 or not prof.any():
        return max(4.0, len(prof) / 11)
    ac = np.correlate(prof, prof, "full")[len(prof) - 1:]
    lags = np.arange(4, min(60, len(prof) // 2))
    return float(lags[np.argmax(ac[lags])])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest"); ap.add_argument("out")
    ap.add_argument("--weights", default="/data/nfs/ruggsea/historical-omr/data/tmp_legato2/segmenter.pt")
    ap.add_argument("--conf", type=float, default=0.7); ap.add_argument("--imgsz", type=int, default=640)
    ap.add_argument("--device", default="cpu")
    a = ap.parse_args()
    from ultralytics import YOLO
    model = YOLO(a.weights)
    out = Path(a.out)
    done = json.loads(out.read_text()) if out.exists() else {}
    rows = [json.loads(l) for l in open(a.manifest) if l.strip()]
    for k, r in enumerate(rows):
        pid = r["page_id"]
        if pid in done:
            continue
        try:
            bgr = cv2.imread(r["image"], cv2.IMREAD_COLOR)   # array input: pool files have no extension, which YOLO's path loader refuses
            if bgr is None:
                raise ValueError("unreadable image")
            t0 = time.time()
            res = model(bgr, conf=a.conf, imgsz=a.imgsz, device=a.device, verbose=False)[0]
            sec = time.time() - t0
            gray = cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)
            systems = []
            for (x0, y0, x1, y1), c in zip(res.boxes.xyxy.cpu().tolist(), res.boxes.conf.cpu().tolist()):
                x0, y0, x1, y1 = [int(round(v)) for v in (x0, y0, x1, y1)]
                systems.append({"box": [x0, y0, x1, y1], "n_staves": None, "conf": round(c, 3),
                                "unit": estimate_unit(gray[y0:y1, x0:x1])})
            systems.sort(key=lambda s: (s["box"][1], s["box"][0]))
            done[pid] = {"status": "ok" if systems else "no_systems", "systems": systems, "sec": round(sec, 3)}
        except Exception as e:  # noqa: BLE001  record the page as failed and go on, like the homr finder
            done[pid] = {"status": "finder_failed", "systems": [], "error": f"{type(e).__name__}: {str(e)[:120]}"}
        tmp = out.with_name("." + out.name)
        tmp.write_text(json.dumps(done)); os.replace(tmp, out)
        print(k, pid, done[pid]["status"], len(done[pid]["systems"]), flush=True)


if __name__ == "__main__":
    main()
