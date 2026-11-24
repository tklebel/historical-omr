"""T193 variant A: for each OLiMPiC scanned TUNING image whose detected system has 3+ staves (a cut-off voice staff on top of the piano pair),
write a crop of the two bottom staves (deskewed at full resolution, margin 3 staff spaces above the treble staff but not past the middle of
the gap to the staff above, 6 spaces below the bass staff). Images with <= 2 staves are NOT written (the baseline output is reused for them: identical input).
usage: python ops/copcrop_crop.py <out dir>   (tuning rows of the manifest only; writes <out>/<page>.png and crop_log.json)"""
import json, sys
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, ".")
from eval import page_pipeline as pp, system_cut

def piano_crop(gray):
    det = pp.detect(gray)
    sy = det["systems"]
    if not sy: return None, {"systems": 0}
    s = sy[-1]
    info = {"systems": len(sy), "n_staves": s["n_staves"]}
    if s["n_staves"] < 3: return None, info
    st = [t for t in system_cut.staves(system_cut._binary(det["image"])) if t[0] >= s["top"] - 1 and t[1] <= s["bottom"] + 1]
    if len(st) < 3: return None, dict(info, staves_found=len(st))
    (t1, b1, sp), (t2, b2, _) = st[-2], st[-1]
    top = max(t1 - 3 * sp, (st[-3][1] + t1) / 2)
    bot = b2 + 6 * sp
    h, w = gray.shape
    m = cv2.getRotationMatrix2D((w / 2, h / 2), det["angle"], 1)          # same rotation as the detector, at full resolution
    rot = cv2.warpAffine(gray, m, (w, h), flags=cv2.INTER_LINEAR, borderValue=255)
    y0, y1 = int(max(0, top / det["scale"])), int(min(h, bot / det["scale"]))
    return rot[y0:y1], dict(info, y0=y0, y1=y1)

if __name__ == "__main__":
    cv2.setNumThreads(1)
    out = Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True)
    log = {}
    for l in open("data/eval/olimpic-scanned/manifest.jsonl"):
        x = json.loads(l)
        if x["tier"] != "tuning": continue
        g = cv2.imread(x["image"], cv2.IMREAD_GRAYSCALE)
        c, info = piano_crop(g)
        info["hw"] = list(g.shape); info["cropped"] = c is not None
        if c is not None: cv2.imwrite(str(out / f"{x['page_id']}.png"), c)
        log[x["page_id"]] = info
    (out / "crop_log.json").write_text(json.dumps(log))
    import collections
    print(collections.Counter((i.get("n_staves"), i["cropped"]) for i in log.values()))
