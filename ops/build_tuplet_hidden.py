"""Training lines whose IMAGE hides the tuplet number and bracket while the LABEL keeps the tuplet tokens (ledger T199, tag TUPRENDER).

Source lines: data/datasets/olimpic-synthetic-lmx/train.jsonl (OLiMPiC 1.0 synthetic; per line a .musicxml next to the png in
data/datasets/olimpic-synthetic/raw/.../samples/). Each line MusicXML is re-rendered with MuseScore 3.6.2 (the renderer OLiMPiC used) in two steps:
MusicXML -> .mscx; every <Tuplet> gets <numberType>2</numberType><bracketType>2</bracketType> (MuseScore: no number, no bracket) and the staff size (<Spatium>) is halved so that the line stays ONE system (at full size about 24% of the lines wrapped to 2 systems; neither a wider page in the .mscx, a -S style file nor the MusicXML changed that); .mscx -> PNG.
(MuseScore ignores show-number="none"/bracket="no" of the MusicXML and ignores a style file, so the .mscx edit is the working route; measured 2026-11-24.)
The label fields (id, score, ekern, lmx, lmx_tokens) are copied unchanged; only "image" changes. All lines go through the same render path, tuplet or not,
so the render style does not tell the tuplet lines apart.

Modes
  --ids ids.json            render exactly these line ids (a json list), rows in that order
  --recipe8000              the recipe of the 8,000 set: pool = olimpic-synthetic-lmx lines not in leak_check.json / work_exclusion.json, sorted by id,
                            Random(0).shuffle (as train/train_smt.py select); ALL tuplet lines of the pool, each drawn --reps times (2) plus a seeded
                            extra copy for the first --extra (280) of a seeded shuffle of them, and non-tuplet lines from the shuffled pool until the total is 8000.
Copies of a line get id "<id>#c2", "#c3"; they share one image file (the training augmentation differs per step).
Output <out>/: images/, train.jsonl, journal (images are skipped when present = resume), build_report.json. Existing datasets are never written.

usage: python ops/build_tuplet_hidden.py --out data/datasets/olimpic-tuplet-hidden-lmx --recipe8000 [--workers 8] [--limit N]
"""
import argparse
import json
import os
import random
import re
import sys
import tempfile
import time
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops"))
D = ROOT / "data/datasets"
SRC = D / "olimpic-synthetic-lmx"
PAD, BATCH = 20, 25
SHRINK = 0.5   # staff size factor: MuseScore wraps a line to 2 systems at 8.27 in (pageWidth in the .mscx changes the page size, not the layout); half-size staves keep it to one system


def is_tuplet(row) -> bool:
    t = row["lmx"].split()
    return "tuplet:start" in t or "tuplet:stop" in t


def pool_rows():
    rows = [json.loads(l) for l in open(SRC / "train.jsonl")]
    skip = set(json.loads((D / "olimpic-synthetic/leak_check.json").read_text())["excluded"])
    w = D / "olimpic-synthetic/work_exclusion.json"
    if w.exists():
        skip |= set(json.loads(w.read_text())["excluded_lines"])
    pool = sorted((r for r in rows if r["id"] not in skip), key=lambda r: r["id"])
    random.Random(0).shuffle(pool)
    return pool


def recipe8000(reps=2, extra=280, total=8000):
    pool = pool_rows()
    tup = [r for r in pool if is_tuplet(r)]
    non = [r for r in pool if not is_tuplet(r)]
    ex = list(tup)
    random.Random(1).shuffle(ex)
    picks = [(r, c) for c in range(1, reps + 1) for r in tup] + [(r, reps + 1) for r in ex[:extra]]
    need = total - len(picks)
    if need > len(non):
        sys.exit(f"{need} non-tuplet lines needed, {len(non)} available")
    return picks + [(r, 1) for r in non[:need]], {"pool": len(pool), "tuplet_in_pool": len(tup), "non_tuplet_in_pool": len(non),
                                                 "tuplet_rows": len(picks), "non_tuplet_rows": need}


RL = DISPLAY = None


def init_worker():
    """One Xvfb per worker; a file lock keeps two workers from taking the same display number."""
    import fcntl
    import render_lines
    global RL, DISPLAY
    RL = render_lines
    with open("/tmp/tuprender_xvfb.lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        RL.XVFB_PROCS, names = RL.start_displays(1)
        DISPLAY = names[0]


def render_batch(job):
    """job = (list of (id, xml path, out png)) -> list of (id, reason or None). One MuseScore start for the whole batch (about 0.9 s start-up each)."""
    items, = job
    rl, display = RL, DISPLAY
    res = []
    try:
        with tempfile.TemporaryDirectory() as d:
            d = Path(d)
            (d / "home").mkdir()
            env = {**os.environ, "DISPLAY": display, "HOME": str(d / "home")}
            jobs = [{"in": str(x), "out": [str(d / f"{k}.mscx")]} for k, (_, x, _) in enumerate(items)]
            (d / "j1.json").write_text(json.dumps(jobs))
            rc = rl.run_group([str(rl.MSCORE), "-j", str(d / "j1.json")], env, 900)
            ok = [k for k in range(len(items)) if (d / f"{k}.mscx").exists()]
            for k in ok:
                s = (d / f"{k}.mscx").read_text()
                (d / f"h{k}.mscx").write_text(s.replace("<Tuplet>", "<Tuplet><numberType>2</numberType><bracketType>2</bracketType>"))
                (d / f"h{k}.mscx").write_text(re.sub(r"<Spatium>([\d.]+)</Spatium>", lambda m: f"<Spatium>{float(m.group(1)) * SHRINK:.5f}</Spatium>", (d / f"h{k}.mscx").read_text()))
            (d / "j2.json").write_text(json.dumps([{"in": str(d / f"h{k}.mscx"), "out": [str(d / f"h{k}.png")]} for k in ok]))
            rc2 = rl.run_group([str(rl.MSCORE), "-j", str(d / "j2.json")], env, 900)
            from PIL import Image, ImageOps
            for k, (i, _, png) in enumerate(items):
                p = d / f"h{k}-1.png"
                if k not in ok or not p.exists():
                    res.append((i, f"musescore failed (exit {rc},{rc2})"))
                    continue
                n_pages = len(list(d.glob(f"h{k}-*.png")))
                im0 = Image.open(p).convert("RGBA")
                im = Image.new("RGBA", im0.size, "white")
                im.alpha_composite(im0)
                im = im.convert("L")
                bb = ImageOps.invert(im).getbbox()
                if bb is None or n_pages != 1:
                    res.append((i, f"blank or {n_pages} pages"))
                    continue
                im = ImageOps.expand(im.crop(bb), PAD, 255)
                png.parent.mkdir(parents=True, exist_ok=True)
                tmp = png.with_name("." + png.name + ".tmp")
                im.save(tmp, format="PNG", optimize=True)
                os.replace(tmp, png)
                res.append((i, None))
    except BaseException:
        raise
    return res


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--ids")
    ap.add_argument("--recipe8000", action="store_true")
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--limit", type=int, default=0, help="first N unique lines only (test)")
    a = ap.parse_args()
    out = Path(a.out)
    if not out.is_absolute():
        out = ROOT / out
    assert D in out.parents and out != SRC and "olimpic-synthetic" not in out.name.replace("olimpic-tuplet", ""), "output must be a new dir under data/datasets"
    if a.recipe8000:
        picks, info = recipe8000()
    else:
        byid = {json.loads(l)["id"]: json.loads(l) for l in open(SRC / "train.jsonl")}
        picks, info = [(byid[i], 1) for i in json.load(open(a.ids))], {}
    if a.limit:
        keep, seen = [], []
        for r, c in picks:
            if r["id"] in seen or len(seen) < a.limit:
                seen.append(r["id"]) if r["id"] not in seen else None
                keep.append((r, c))
        picks = keep
    uniq = {}
    for r, _ in picks:
        uniq.setdefault(r["id"], r)
    todo = []
    for i, r in uniq.items():
        png = out / "images" / (i.replace("samples/", "").replace("/", "_") + ".png")
        if not png.exists():
            todo.append((i, Path(r["image"]).with_suffix(".musicxml"), png))
    t0 = time.time()
    jobs = [(todo[k:k + BATCH],) for k in range(0, len(todo), BATCH)]
    fails = {}
    with Pool(a.workers, initializer=init_worker) as p:
        for batch in p.imap_unordered(render_batch, jobs):
            for i, why in batch:
                if why:
                    fails[i] = why
    wall = time.time() - t0
    rows = []
    for r, c in picks:
        i = r["id"]
        png = out / "images" / (i.replace("samples/", "").replace("/", "_") + ".png")
        if i in fails or not png.exists():
            continue
        rows.append({**r, "id": i if c == 1 else f"{i}#c{c}", "image": str(png)})
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / ".train.jsonl.tmp"
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
    os.replace(tmp, out / "train.jsonl")
    rep = {**info, "rows": len(rows), "unique_lines": len(uniq), "rendered_now": len(todo) - len(fails), "failed": fails, "wall_s": round(wall, 1),
           "workers": a.workers, "tuplet_rows_written": sum(is_tuplet(r) for r in rows), "label_fields_copied_unchanged": True}
    (out / "build_report.json").write_text(json.dumps(rep, indent=1))
    print(json.dumps({k: v for k, v in rep.items() if k != "failed"}), "failed", len(fails))


if __name__ == "__main__":
    main()
