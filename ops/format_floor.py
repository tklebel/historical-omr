"""Conversion floor: score of the CORRECT answer pushed through a target format and back, against itself.

For each eval set with MusicXML ground truth, the first N pages go  MusicXML -> format -> MusicXML  and the result is
scored against the original with the project scorer (musicdiff --ml_training_evaluation, pooled NED = sum ed / sum numsyms,
as train/kern_target.roundtrip). Formats:
  kern  musicxml2hum -> hum2xml with eval/convert_kern.convert (olimpic-scanned: train/kern_target ekern functions, the
        piano-system path); includes the converter21 fallback of convert_kern, reported per page in `converters`.
  lmx   linearized-musicxml Python API (run in a separate venv, --lmx-python), one part per file: the piano part.
Failures (no output, or dropped by musicdiff) are counted with reasons, never dropped from the report.

usage: python ops/format_floor.py [N=100] [--lmx-python PATH] [--sets a,b] [--out-dir data/reports]
       python ops/format_floor.py --lmx-worker in.musicxml out.musicxml     (internal, runs inside the lmx venv)
"""
import collections
import json
import multiprocessing
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
SETS = ["olimpic-scanned", "openscore-lieder-camera", "openscore-quartets-camera", "collabscore", "musicorpus-test"]
LMX_PYTHON = os.environ.get("LMX_PYTHON", "")
TIMEOUT = 180


def lmx_worker(src, dst):
    import xml.etree.ElementTree as ET
    from lmx.linearization.Delinearizer import Delinearizer
    from lmx.linearization.Linearizer import Linearizer
    from lmx.symbolic.MxlFile import MxlFile
    from lmx.symbolic.part_to_score import part_to_score
    mxl = MxlFile(ET.parse(src))
    try:
        part = mxl.get_piano_part()
    except AttributeError:  # no instrument-name in the file: lmx cannot say which part is the piano
        parts = mxl.tree.findall("part")
        if len(parts) != 1:
            raise Exception(f"{len(parts)} parts, none identified as piano")
        part = parts[0]
    lin = Linearizer(errout=sys.stderr)
    lin.process_part(part)
    dele = Delinearizer(errout=sys.stderr)
    dele.process_text(" ".join(lin.output_tokens))
    part_to_score(dele.part_element).write(dst, encoding="utf-8", xml_declaration=True)


def reason_of(e):
    return f"{type(e).__name__}: {str(e)[:80]}".replace("\n", " ")


def to_lmx_and_back(gt, out):
    """-> (ok, reason). Runs the lmx venv in a subprocess."""
    if not LMX_PYTHON:
        return False, "no --lmx-python"
    r = subprocess.run([LMX_PYTHON, str(Path(__file__).resolve()), "--lmx-worker", str(gt), str(out)],
                       capture_output=True, text=True, timeout=TIMEOUT)
    if r.returncode != 0 or not Path(out).exists():
        errs = [l for l in r.stderr.splitlines() if re.match(r"\w*(Error|Exception)\b", l)]
        return False, "lmx: " + (errs[-1][:70] if errs else f"exit {r.returncode}")
    return True, "ok"


def to_kern_and_back(gt, out, piano_system):
    sys.path.insert(0, str(ROOT))
    from train import kern_target as kt
    if piano_system:
        ek, why = kt.musicxml_to_ekern_or_reason(gt)
        if ek is None:
            return False, "to kern: " + why
        how = kt.ekern_to_musicxml(ek, out)
    else:
        from eval.convert_kern import convert
        r = subprocess.run([str(kt.MUSICXML2HUM), str(gt)], capture_output=True, text=True, timeout=TIMEOUT)
        if r.returncode != 0 or not r.stdout.strip():
            return False, "to kern: musicxml2hum failed" + (f" ({r.stderr.strip().splitlines()[0][:50]})" if r.stderr.strip() else " (empty output)")
        try:
            how = convert(r.stdout, str(kt.HUM2XML), Path(out))
        except Exception as e:  # a page the converters crash on is a counted failure
            Path(out).unlink(missing_ok=True)
            return False, "from kern: " + reason_of(e)
    split = sorted(Path(out).parent.glob(Path(out).stem + "-*.musicxml"))
    if not Path(out).exists() and split:  # music21 writes one file per score when the score is not well formed
        for f in split:
            f.unlink()
        return False, "from kern: converter21 fallback wrote split files, no single output"
    if not Path(out).exists():
        return False, "from kern: " + how.split(":")[0][:60] + (how[len(how.split(":")[0]):][:60] if ":" in how else "")
    return True, how


def convert_page(args):
    """(idx, gt, fmt, piano_system, out) -> (idx, ok, reason). Never raises: any exception is the page's failure reason."""
    idx, gt, fmt, piano_system, out = args
    try:
        ok, why = to_lmx_and_back(gt, out) if fmt == "lmx" else to_kern_and_back(gt, out, piano_system)
    except subprocess.TimeoutExpired:
        ok, why = False, "timeout"
    except Exception as e:
        ok, why = False, "crash " + reason_of(e)
    if not ok:
        Path(out).unlink(missing_ok=True)
    return idx, ok, why


def score_pairs(pairs):
    """pairs: list of (gt_path, pred_path) -> {pair index: {ed, numsyms}}. Pairs musicdiff drops are absent."""
    from eval.harness import _parse_csv
    if not pairs:
        return {}
    with tempfile.TemporaryDirectory() as work:
        work = Path(work)
        for sub in ("gt", "pred", "out"):
            (work / sub).mkdir()
        for i, (g, p) in enumerate(pairs):
            shutil.copy(g, work / "gt" / f"{i}.musicxml")
            shutil.copy(p, work / "pred" / f"{i}.musicxml")
        subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                        "--predicted_folder", "pred", "--output_folder", "out"], cwd=work, capture_output=True, check=True)
        return _parse_csv(work / "out" / "output.csv")


def pooled_ned(per_page):
    ed, syms = sum(p["ed"] for p in per_page.values()), sum(p["numsyms"] for p in per_page.values())
    return (ed / syms if syms else None), ed, syms


def run_set(name, fmt, rows, work, nproc=8):
    piano = name == "olimpic-scanned"
    work = Path(work)
    work.mkdir(parents=True, exist_ok=True)
    jobs = [(i, r["gt"], fmt, piano, str(work / f"{i}.musicxml")) for i, r in enumerate(rows)]
    with multiprocessing.Pool(nproc) as pool:
        res = pool.map(convert_page, jobs, chunksize=1)
    converted = [i for i, ok, _ in res if ok]
    reasons = collections.Counter(why for _, ok, why in res if not ok)
    converters = collections.Counter(why for _, ok, why in res if ok)
    scored = score_pairs([(rows[i]["gt"], str(work / f"{i}.musicxml")) for i in converted])
    dropped = len(converted) - len(scored)
    if dropped:
        reasons["musicdiff dropped the pair (unparseable)"] += dropped
    ned, ed, syms = pooled_ned(scored)
    return {"pages_tried": len(rows), "converted": len(converted), "failed": len(rows) - len(scored),
            "failed_by_reason": dict(reasons), "scored": len(scored), "pooled_ned": ned, "sum_ed": ed,
            "sum_numsyms": syms, "converters": dict(converters)}


def load_rows(name, n):
    rows = [json.loads(l) for l in (ROOT / "data/eval" / name / "manifest.jsonl").read_text().splitlines() if l.strip()]
    if name == "olimpic-scanned":
        rows = [r for r in rows if r["tier"] == "tuning"]
    return rows[:n]


def markdown(report, n):
    out = [f"# Conversion floor (first {n} pages per set; correct answer through the format and back, scored against itself)", "",
           "Pooled NED = sum ed / sum numsyms over scored pages (musicdiff --ml_training_evaluation). Failed pages are not in the NED.", "",
           "| set | format | tried | converted | scored | failed | pooled NED | failure reasons |", "|---|---|---|---|---|---|---|---|"]
    for s, fmts in report["sets"].items():
        for f, r in fmts.items():
            ned = "n/a" if r["pooled_ned"] is None else f"{r['pooled_ned']:.4f}"
            why = "; ".join(f"{k} x{v}" for k, v in r["failed_by_reason"].items()) or "-"
            out.append(f"| {s} | {f} | {r['pages_tried']} | {r['converted']} | {r['scored']} | {r['failed']} | {ned} | {why} |")
    return "\n".join(out) + "\n"


def main(argv):
    global LMX_PYTHON
    if argv and argv[0] == "--lmx-worker":
        return lmx_worker(argv[1], argv[2])
    n, sets, out_dir = 100, SETS, ROOT / "data/reports"
    it = iter(argv)
    for a in it:
        if a == "--lmx-python":
            LMX_PYTHON = next(it)
        elif a == "--sets":
            sets = next(it).split(",")
        elif a == "--out-dir":
            out_dir = Path(next(it))
        else:
            n = int(a)
    t0 = time.time()
    report = {"n": n, "sets": {}, "lmx_python": LMX_PYTHON}
    with tempfile.TemporaryDirectory() as tmp:
        for s in sets:
            rows = load_rows(s, n)
            report["sets"][s] = {}
            for fmt in ("kern", "lmx"):
                report["sets"][s][fmt] = run_set(s, fmt, rows, Path(tmp) / s / fmt)
                print(s, fmt, {k: v for k, v in report["sets"][s][fmt].items() if k != "converters"}, flush=True)
    report["runtime_s"] = round(time.time() - t0)
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "format_floor.json").write_text(json.dumps(report, indent=1))
    (out_dir / "format_floor.md").write_text(markdown(report, n))


if __name__ == "__main__":
    main(sys.argv[1:])
