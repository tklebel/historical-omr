"""LMX-plus labels for the Verovio rows of a rendered set (default data/datasets/rendered-128k-lmx).

The per-system MusicXML of those rows was not kept. Here it is rebuilt through the SAME code as ops/render_lines.py (verovio_flags with the page width
of the score id, apply_breaks, split_systems, system_xml) and linearised by the LMX-plus linearizer (train/lmxplus_target.py) after the key repair of
ops/convert_multipart.py, as its lmx worker does. A row is kept only when strip_plus(lmxplus) equals the row's existing "lmx" string exactly.
Row ids stay the ones of the source set, so its leak_check.json / work_exclusion.json apply (copied to <out>/../<out name without -lmx>/).

usage: .venv/bin/python ops/relabel_lmxplus.py --limit 500 [--workers 48] [--work DIR]     first N verovio rows, writes nothing under data/datasets
       .venv/bin/python ops/relabel_lmxplus.py --full  [--workers 48] [--work DIR]
The per-score results are journaled in --work (resume point); source data is only read.
"""
import argparse
import collections
import csv
import io
import json
import os
import shutil
import sys
import tempfile
import time
import zipfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
for p in (ROOT, ROOT / "ops", ROOT / "train"):
    sys.path.insert(0, str(p))
LMX_PYTHON = os.environ.get("LMX_PYTHON", str(ROOT / "data/tools/lmxenv/bin/python"))
SRC = ROOT / "data/datasets/rendered-128k-lmx"
OUT = ROOT / "data/datasets/rendered-plus-verovio-lmx"
MAX_LEN = 1512


def lmx_worker_main():
    """Inside the lmx venv. stdin: one {"src"} json per line; stdout: {"ok","lmxplus","lmx","mode","lin_errors"}."""
    from lmx.symbolic.MxlFile import MxlFile
    from convert_multipart import fix_keys
    from lmxplus_target import _plus_classes
    LinearizerPlus, _ = _plus_classes()
    reply, sys.stdout = sys.stdout, sys.stderr
    for line in sys.stdin:
        try:
            tree = ET.parse(json.loads(line)["src"])
            fix_keys(tree.getroot())
            mxl = MxlFile(tree)
            parts = tree.getroot().findall("part")
            try:
                chosen, mode = [mxl.get_piano_part()], "piano"
            except Exception:
                chosen, mode = parts, "single" if len(parts) == 1 else "all_parts"
            if mode == "all_parts":
                out = {"ok": False, "reason": "not one part"}
            else:
                errs = io.StringIO()
                lin = LinearizerPlus(errout=errs)
                for p in chosen:
                    lin.process_part(p)
                out = {"ok": True, "lmxplus": " ".join(lin.output_tokens), "mode": mode, "lin_errors": len(errs.getvalue().splitlines())}
        except Exception as e:
            out = {"ok": False, "reason": f"{type(e).__name__}: {str(e)[:80]}".replace("\n", " ")}
        reply.write(json.dumps(out) + "\n")
        reply.flush()


if "--lmx-worker" in sys.argv:
    lmx_worker_main()
    sys.exit(0)

import render_lines as rl  # noqa: E402  (needs the .venv: verovio, olimpic app)
import subprocess, select  # noqa: E402

_proc = None


def lmx_call(path):
    global _proc
    if _proc is None or _proc.poll() is not None:
        _proc = subprocess.Popen([LMX_PYTHON, str(Path(__file__).resolve()), "--lmx-worker"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    try:
        _proc.stdin.write(json.dumps({"src": str(path)}) + "\n")
        _proc.stdin.flush()
        if not select.select([_proc.stdout], [], [], 120)[0]:
            raise TimeoutError
        line = _proc.stdout.readline()
        if not line:
            raise EOFError
        return json.loads(line)
    except (TimeoutError, EOFError, BrokenPipeError) as e:
        _proc.kill()
        _proc.wait()
        _proc = None
        return {"ok": False, "reason": "lmx worker timeout" if isinstance(e, TimeoutError) else "lmx worker died"}


def job_fn(job):
    """job = (score dict with "mxl", None, None, ("verovio",)) and extra: wanted indices through the module global WANT. -> {"score","rows":{idx: result}}"""
    score = job[0]
    cid = Path(score["mxl"]).stem
    want = WANT[score["mxl"]]
    res = {}
    xml = rl.read_mxl(rl.RAW / score["mxl"])
    root = ET.fromstring(xml)
    fail = lambda why: {"score": score["mxl"], "rows": {i: {"ok": False, "reason": why} for i in want}}
    if root.tag != "score-partwise" or not root.findall("part"):
        return fail("layout: not partwise")
    if RENDERER == "verovio":
        n_measures = len(rl.measures_of(root.findall("part")[0]))
        flags, why = rl.verovio_flags(xml, cid, n_measures)
        if why:
            return fail("layout: " + why)
        if any(len(rl.measures_of(p)) != n_measures for p in root.findall("part")):
            return fail("layout: parts differ in measure count")
    else:   # musescore: the re-export (mxl only, no svg/png) carries the breaks and is the source of the labels
        with tempfile.TemporaryDirectory() as d:
            why = musescore_export_mxl(xml, Path(d), rl._display)
            if why:
                return fail("layout: " + why)
            with zipfile.ZipFile(Path(d) / "out.mxl") as z:
                root = ET.fromstring(z.read(next(n for n in z.namelist() if not n.startswith("META-INF") and n.endswith(".xml"))))
        parts = root.findall("part")
        if any(len(rl.measures_of(p)) != len(rl.measures_of(parts[0])) for p in parts):
            return fail("layout: parts differ in measure count")
        flags = rl.flags_of_first_part(root)
    rl.apply_breaks(root, flags)
    systems, why = rl.split_systems(root)
    if why:
        return fail("layout: " + why)
    with tempfile.TemporaryDirectory() as d:
        for i in want:
            if i >= len(systems):
                res[i] = {"ok": False, "reason": "system index beyond the rebuilt layout"}
                continue
            path = Path(d) / f"s{i}.musicxml"
            path.write_bytes(rl.system_xml(root, systems[i][1]))
            res[i] = lmx_call(path)
    return {"score": score["mxl"], "rows": res}


def musescore_export_mxl(xml: bytes, work: Path, display):
    """render_lines.musescore_convert asking for out.mxl alone. -> reason or None."""
    (work / "home").mkdir(exist_ok=True)
    (work / "in.musicxml").write_bytes(xml)
    (work / "job.json").write_text(json.dumps([{"in": str(work / "in.musicxml"), "out": [str(work / "out.mxl")]}]))
    rc = rl.run_group([str(rl.MSCORE), "-j", str(work / "job.json")], {**os.environ, "DISPLAY": display, "HOME": str(work / "home")}, 240)
    if rc is None:
        return "musescore timeout"
    if rc != 0 or not (work / "out.mxl").exists():
        return f"musescore failed (exit {rc})"
    return None


WANT = {}
RENDERER = "verovio"
MISMATCH = []


def run(rows, workers, work: Path, report_extra):
    import train.lmxplus_target as lp
    DIR = lp.DIRECTION_SET
    cid_rows = collections.defaultdict(list)
    for r in rows:
        cid_rows[r["score"]].append(r)
    csv.field_size_limit(1 << 30)
    mxl_of = {}
    for r in csv.DictReader(open(rl.PDMX / "PDMX.csv", newline="")):
        m = r["mxl"].lstrip("./")
        if Path(m).stem in cid_rows:
            mxl_of[Path(m).stem] = m
    missing = set(cid_rows) - set(mxl_of)
    if missing:
        sys.exit(f"{len(missing)} scores not in PDMX.csv, e.g. {sorted(missing)[:3]}")
    scores = [{"mxl": mxl_of[c], "license": ""} for c in cid_rows]
    for s in scores:
        WANT[s["mxl"]] = sorted(int(r["id"].rsplit("/s", 1)[1]) for r in cid_rows[Path(s["mxl"]).stem])
    t0 = time.time()
    rl.extract(scores)
    print(f"extracted/checked {len(scores)} raw scores in {time.time() - t0:.0f}s", flush=True)
    work.mkdir(parents=True, exist_ok=True)
    jpath = work / "journal.jsonl"
    done = {}
    if jpath.exists():
        for l in open(jpath):
            e = json.loads(l)
            done[e["score"]] = e
    todo = [(s, None, None, (RENDERER,)) for s in scores if s["mxl"] not in done]
    print(f"{len(done)} scores journaled, {len(todo)} to do", flush=True)
    rl.run_job = job_fn   # run_pool's workers call run_job
    procs, names = rl.start_displays(workers) if RENDERER == "musescore" else ([], [None])
    t0 = time.time()
    try:
        with open(jpath, "a") as j:
            for n, res in enumerate(rl.run_pool(todo, workers, names), 1):
                if "by" in res:   # run_pool's crashed(): worker died or stuck
                    why = "; ".join(next(iter(res["by"].values()))["counts"])
                    res = {"score": res["score"], "rows": {str(i): {"ok": False, "reason": "crash: " + why} for i in WANT[res["score"]]}}
                res["rows"] = {str(k): v for k, v in res["rows"].items()}
                j.write(json.dumps(res) + "\n")
                j.flush()
                done[res["score"]] = res
                if n % 200 == 0:
                    print(f"{time.strftime('%T')} {n}/{len(todo)} scores, {n / (time.time() - t0):.2f}/s", flush=True)
    finally:
        for p in procs:
            p.terminate()
    elapsed = time.time() - t0
    drops, out, dirs, tot_dir = collections.Counter(), [], 0, 0
    for r in rows:
        res = done[mxl_of[r["score"]]]["rows"].get(r["id"].rsplit("/s", 1)[1])
        if res is None or not res["ok"]:
            drops["rebuild/linearize failed: " + (res or {}).get("reason", "no result")[:70]] += 1
            continue
        if lp.strip_plus(res["lmxplus"]) != r["lmx"]:
            drops["strip_plus(lmxplus) != lmx"] += 1
            a, b = lp.strip_plus(res["lmxplus"]).split(), r["lmx"].split()
            k = next((i for i, (x, y) in enumerate(zip(a, b)) if x != y), min(len(a), len(b)))
            MISMATCH.append({"id": r["id"], "n_stripped": len(a), "n_lmx": len(b), "first_diff_at": k, "stripped": a[max(0, k - 6):k + 6], "lmx": b[max(0, k - 6):k + 6]})
            continue
        toks = res["lmxplus"].split()
        n_dir = sum(t in DIR for t in toks)
        out.append({**r, "lmxplus": res["lmxplus"], "lmxplus_tokens": len(toks), "n_direction_tokens": n_dir})
    return out, drops, elapsed, len(todo)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--full", action="store_true")
    ap.add_argument("--workers", type=int, default=48)
    ap.add_argument("--work", type=Path, required=True)
    ap.add_argument("--src", type=Path, default=SRC)
    ap.add_argument("--renderer", choices=("verovio", "musescore"), default="verovio")
    ap.add_argument("--out", type=Path)
    a = ap.parse_args()
    if bool(a.limit) == a.full:
        sys.exit("give exactly one of --limit N, --full")
    global RENDERER
    RENDERER = a.renderer
    a.out = a.out or ROOT / f"data/datasets/rendered-plus-{a.renderer}-lmx"
    rows = [r for r in map(json.loads, open(a.src / "train.jsonl")) if r["id"].startswith(a.renderer + "/")]
    if a.limit:
        rows = rows[:a.limit]
    print(f"{len(rows)} {a.renderer} rows of {a.src}", flush=True)
    out, drops, elapsed, n_scores_run = run(rows, a.workers, a.work, None)
    import train.lmxplus_target as lp
    vocab = set(json.load(open(ROOT / "train/vocab_lmxplus.json"))["w2i"])
    oov = collections.Counter(t for r in out for t in r["lmxplus"].split() if t not in vocab)
    n_oov_rows = sum(any(t not in vocab for t in r["lmxplus"].split()) for r in out)
    if n_oov_rows:
        drops["direction token outside vocab_lmxplus.json"] = n_oov_rows
    out = [r for r in out if all(t in vocab for t in r["lmxplus"].split())]   # no vocabulary change: rows with a direction token outside vocab_lmxplus.json are dropped
    lens = sorted((r["lmxplus_tokens"] for r in out), reverse=True)
    dc = collections.Counter(t for r in out for t in r["lmxplus"].split() if t in lp.DIRECTION_SET)
    rep = {"rows_attempted": len(rows), "rows_matched_strip_equals_lmx": len(out) + n_oov_rows, "rows_written": len(out), "rows_dropped": len(rows) - len(out), "dropped_out_of_vocab": n_oov_rows, "dropped_by_reason": dict(drops.most_common()),
           "match_rate": (len(out) + n_oov_rows) / len(rows), "rows_with_direction_token": sum(r["n_direction_tokens"] > 0 for r in out),
           "direction_tokens_total": sum(dc.values()), "direction_token_counts": dict(dc.most_common()), "longest_lmxplus": lens[:5],
           "rows_over_MAX_LEN": sum(l + 2 > MAX_LEN for l in lens), "MAX_LEN": MAX_LEN, "out_of_vocab_tokens_of_dropped_rows": dict(oov),
           "scores_run_this_invocation": n_scores_run, "seconds_this_invocation": round(elapsed, 1), "workers": a.workers,
           "source": str(a.src.relative_to(ROOT)), "command": " ".join(sys.argv)}
    print(json.dumps(rep, indent=1))
    if a.limit:
        (a.work / f"report_limit{a.limit}.json").write_text(json.dumps(rep, indent=1))
        (a.work / f"mismatch_examples_limit{a.limit}.json").write_text(json.dumps(MISMATCH[:20], indent=1))
        return
    a.out.mkdir(parents=True, exist_ok=True)
    tmp = a.out / ".train.jsonl.tmp"
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in out))
    os.replace(tmp, a.out / "train.jsonl")
    (a.out / "build_report.json").write_text(json.dumps(rep, indent=1))
    leak = a.out.parent / a.out.name.removesuffix("-lmx")
    leak.mkdir(parents=True, exist_ok=True)
    for name in ("leak_check.json", "work_exclusion.json"):
        for d in (a.src.parent / a.src.name.removesuffix("-lmx"), a.src):
            if (d / name).exists():
                shutil.copy2(d / name, leak / name)
                break


if __name__ == "__main__":
    main()
