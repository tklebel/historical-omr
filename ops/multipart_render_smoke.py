"""Smoke test: render multi-part PDMX systems (2-4 tracks) with the existing builder (ops/render_lines.py, MuseScore and Verovio halves), label them with
ekern (all spines, as the builder) and LMX-multi (train/lmxmulti_target.py: part markers + lyric markers, lyric text in a side list). Writes only under --out.
usage: python ops/multipart_render_smoke.py --scores 120 --workers 8 --out /tmp/multipart_smoke [--tracks 2,3,4] [--cap 36]
Output: out/rows.jsonl (builder rows + "lmxmulti", "lyrics"), out/summary.json (timings, counts)."""
import argparse, collections, hashlib, json, os, random, select, shutil, subprocess, sys, time
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT / "train")); sys.path.insert(0, str(ROOT))
import render_lines as rl
import lmxmulti_target as mt
ap = argparse.ArgumentParser()
ap.add_argument("--scores", type=int, default=120); ap.add_argument("--workers", type=int, default=8); ap.add_argument("--out", type=Path, required=True)
ap.add_argument("--source", choices=["pdmx", "lieder", "quartets"], default="pdmx"); ap.add_argument("--tracks", default="2,3,4"); ap.add_argument("--cap", type=int, default=36); ap.add_argument("--seed", type=int, default=0)
a = ap.parse_args()
rl.CAP, rl.NESTED = a.cap, True
_lw = None


def lmx_multi(path):
    global _lw
    if _lw is None or _lw.poll() is not None:
        _lw = subprocess.Popen([mt.LMX_PYTHON, str(Path(mt.__file__).resolve()), "--linearize"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    _lw.stdin.write(str(path) + "\n"); _lw.stdin.flush()
    if not select.select([_lw.stdout], [], [], 120)[0]:
        _lw.kill(); _lw = None
        return {"error": "timeout"}
    line = _lw.stdout.readline()
    return json.loads(line) if line else {"error": "worker died"}


def label_system(xml, want_lmx, work):
    path = work / "system.musicxml"
    path.write_bytes(xml)
    ok, ekern, *_ = rl.cm.to_kern_mp(path, None)
    if not ok:
        return None, None, ekern
    x = lmx_multi(path)
    if "error" in x:
        return ekern, None, "lmxmulti: " + x["error"]
    key = hashlib.md5(ekern.encode()).hexdigest()
    with open(a.out / "sidecar.jsonl", "a") as f:
        f.write(json.dumps({"k": key, "lyrics": x["lyrics"]}, ensure_ascii=False) + "\n")
    return ekern, x["tokens"], None


rl.label_system = label_system
a.out.mkdir(parents=True, exist_ok=True)
if a.source == "pdmx":
    scores, counts = rl.select_scores(a.seed, tuple(a.tracks.split(",")))
else:  # OpenScore Lieder / String Quartets mxl files, eval works (IMSLP ids of the camera sets) left out
    import glob
    from eval.ingest_calibration_olimpic import song_meta
    base = ROOT / ("data/raw/github.com/OpenScore__Lieder@38c5db510224" if a.source == "lieder" else "data/raw/github.com/OpenScore__StringQuartets@9be3df2ace48")
    ev = {int(json.loads(l)["song"].removeprefix("IMSLP")) for d in ("lieder", "quartets") for t in ("dev", "test") for l in open(ROOT / f"data/eval/openscore-{d}-camera-{t}/manifest.jsonl")}
    meta = song_meta(base) if a.source == "lieder" else {}
    files = sorted(glob.glob(str(base / "**/*.mxl"), recursive=True))
    scores = [{"mxl": f, "license": "CC0"} for f in files if not (meta.get(Path(f).stem[2:], {}).get("imslp_file") in ev)]
    counts = {"files": len(files), "after_eval_exclusion": len(scores)}
    random.Random(a.seed).shuffle(scores)
    for i, s in enumerate(scores):
        s["renderer"] = "musescore" if i % 2 == 0 else "verovio"
sample = scores if a.scores >= len(scores) else random.Random(a.seed).sample(scores, a.scores)
t0 = time.time()
if a.source == "pdmx":
    rl.extract(sample)
t_extract = time.time() - t0
min_notes = json.loads((rl.OUT / "note_threshold.json").read_text())["min_notes"]
procs, names = rl.start_displays(a.workers)
tmp = a.out / "images_tmp"
t0 = time.time()
try:
    res = list(rl.run_pool([(s, min_notes, a.out, (s["renderer"],)) for s in sample], a.workers, names))
finally:
    for p in procs:
        p.terminate()
wall = time.time() - t0
rows, c, per_ren = [], collections.Counter(), collections.defaultdict(collections.Counter)
for r in res:
    for ren, v in r["by"].items():
        c.update(v["counts"]); per_ren[ren].update(v["counts"]); rows += [dict(x, renderer=ren) for x in v["rows"]]
(a.out / "rows.jsonl").write_text("".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows))
with_lmx = [x for x in rows if x["lmx"]]
summary = {"selectable_scores_by_filter": counts, "scores_rendered": a.scores, "workers": a.workers, "wall_seconds_render": round(wall, 1), "seconds_extract": round(t_extract, 1),
           "loadavg_end": os.getloadavg(), "rows_with_ekern": len(rows), "rows_with_lmxmulti": len(with_lmx),
           "rows_multipart_lmx(part token)": sum("part" in x["lmx"].split() for x in with_lmx),
           "rows_with_lyric_tokens": sum(any(t.startswith("lyric:") for t in x["lmx"].split()) for x in with_lmx),
           "lines_per_hour_at_this_worker_count": round(len(with_lmx) / wall * 3600), "lines_per_score": round(len(with_lmx) / a.scores, 2),
           "lmx_tokens_mean": round(sum(len(x["lmx"].split()) for x in with_lmx) / max(1, len(with_lmx)), 1),
           "lmx_over_1510": sum(len(x["lmx"].split()) > 1510 for x in with_lmx),
           "counts": {k: v for k, v in sorted(c.items(), key=lambda kv: -kv[1])},
           "counts_by_renderer": {k: dict(v) for k, v in per_ren.items()}}
(a.out / "summary.json").write_text(json.dumps(summary, indent=1))
print(json.dumps(summary, indent=1))
