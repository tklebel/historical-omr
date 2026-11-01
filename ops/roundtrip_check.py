"""Round-trip check of the format conversions of one source: does the kern / LMX output still say what the MusicXML said?

usage: .venv/bin/python ops/roundtrip_check.py <source id> [--suffix mp] [--workers 2] [--n 50]
Sample: the first 50 inputs (fewer if fewer) of the rows whose conversion to that format is ok, ordered by sha256 of the input name
(row "input" in results.jsonl). No random numbers, so the same sample every run (the "seed 0").
Each sampled format file goes back to MusicXML (kern: train/kern_target.ekern_to_musicxml; LMX: lmx Delinearizer in data/tools/lmxenv)
and is compared with the original MusicXML (LMX: the piano part only, the part the linearizer saw; kern: the whole file):
  notes_match_rate     files with the same number of notes (pitched and unpitched; rests are not notes) / n_back_ok
  notes_and_rests_match_rate  files where notes AND rests match (the old, stricter notes number: kept beside notes_match_rate so the rule change is visible)
  rests_match_rate     files with the same number of rests / n_back_ok (informative: converters add filler rests and show invisible ones)
  measures_match_rate  files with the same number of measures / n_back_ok
  pitch_match_rate     pitches of the original found again in the same measure (multiset per measure index, spelling+octave) / pitches in the originals
  ned_pooled           musicdiff --ml_training_evaluation, sum ed / sum numsyms over the files it scored (null if none)
Any crash, timeout (60 s per step) or unparseable output is a failure with a reason, never a match; the denominators are in `denominators`.
--suffix mp reads results_mp.jsonl, kern_mp/, lmx_mp/ and writes roundtrip_mp.json; if results_mp.jsonl is missing it exits 2.
With --suffix the LMX target of each file is the one results_mp.jsonl says (lmx_mode): piano = the piano part (keys repaired as in convert_multipart),
single = the only part, all_parts = every part in file order; the LMX text is cut into parts by lmx_part_tokens, each part is delinearized
alone, and original and back are compared part by part (notes, measures, pitches summed over the parts; NED on one score holding all parts).
kern is always compared with the whole original MusicXML, all parts; with --suffix any number of spines is accepted and they become staves of
one part (ekern_any_to_musicxml), original and back are both merged by measure index.
"""
import argparse
import hashlib
import json
import os
import signal
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from collections import Counter
from multiprocessing import Pool
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
LMX_PYTHON = os.environ.get("LMX_PYTHON", str(ROOT / "data/tools/lmxenv/bin/python"))
TIMEOUT = 60
for v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):  # one core per worker; musicdiff otherwise fans out over the box
    os.environ.setdefault(v, "1")


def reason_of(e):
    return f"{type(e).__name__}: {str(e)[:60]}".replace("\n", " ")


def stats(parts):
    """-> (n_notes, n_measures, [Counter of pitches per measure index], n_rests); parts = <part> elements, merged by measure index.
    n_notes counts pitched and unpitched notes, every tied piece as a note (tried and dropped 2026-11-01: counting a tie chain as one note fixed
    a dotted whole that hum2xml writes as three tied pieces, github.com-5d86e302 Chopin Op. 9 No. 1, but made 3 other files of that source differ).
    Rests are counted apart (n_rests), because the converters add and change them
    (hum2xml / converter21 pad voices with filler rests, 2,301 in one file of github.com-6c86fc50, and Sibelius invisible rests come back
    visible), which is not a change to the music."""
    n_notes, n_rests, per_measure = 0, 0, []
    for part in parts:
        for i, m in enumerate(part.findall("measure")):
            if i == len(per_measure):
                per_measure.append(Counter())
            for note in m.findall("note"):
                if note.find("rest") is not None:
                    n_rests += 1
                    continue
                n_notes += 1
                p = note.find("pitch")
                if p is not None:
                    per_measure[i][f"{p.findtext('step')}{p.findtext('alter', '0')}/{p.findtext('octave')}"] += 1
    return n_notes, len(per_measure), per_measure, n_rests


def stats_groups(parts, groups):
    """parts = all <part> elements of one score; groups = how many of them belong to each source part -> one stats triple per group."""
    out, i = [], 0
    for g in groups:
        out.append(stats(parts[i:i + g]))
        i += g
    return out


def compare_groups(orig, back):
    """Part-by-part: lists of stats triples -> compare() summed over the pairs; a different number of parts is never equal."""
    pairs = [compare(o, b) for o, b in zip(orig, back)] + [compare(o, (0, 0, [], 0)) for o in orig[len(back):]]
    same_shape = len(orig) == len(back)
    return {"notes_equal": same_shape and all(c["notes_equal"] for c in pairs),
            "rests_equal": same_shape and all(c["rests_equal"] for c in pairs),
            "measures_equal": same_shape and all(c["measures_equal"] for c in pairs),
            "pitches": sum(c["pitches"] for c in pairs), "pitches_found": sum(c["pitches_found"] for c in pairs)}


def compare(orig, back):
    """stats tuples (a 3-tuple has no rests: 0) -> dict(notes_equal, rests_equal, measures_equal, pitches, pitches_found)."""
    (n0, m0, pm0, *r0), (n1, m1, pm1, *r1) = orig, back
    total = sum(sum(c.values()) for c in pm0)
    found = sum(sum((c & pm1[i]).values()) for i, c in enumerate(pm0) if i < len(pm1))
    return {"notes_equal": n0 == n1, "rests_equal": (r0 or [0]) == (r1 or [0]), "measures_equal": m0 == m1, "pitches": total, "pitches_found": found}


# ---- LMX back-conversion, run inside the lmx venv: --lmx-back <orig.musicxml> <in.lmx> <back.musicxml> <ref.musicxml> [mode] [part tokens json] ----
def combine(scores):
    """list of ElementTree scores (one source part each) -> (one ElementTree holding all their <part>s, [parts per score])."""
    root = scores[0].getroot()
    groups = [len(root.findall("part"))]
    for k, sc in enumerate(scores[1:], 1):
        r = sc.getroot()
        groups.append(len(r.findall("part")))
        for e in r.find("part-list").findall("score-part") + r.findall("part"):
            e.set("id", f"{e.get('id')}_{k}")
            (root.find("part-list") if e.tag == "score-part" else root).append(e)
    return scores[0], groups


def lmx_back(orig, lmx, back, ref, mode="", part_tokens=""):
    from lmx.linearization.Delinearizer import Delinearizer
    from lmx.symbolic.MxlFile import MxlFile
    from lmx.symbolic.part_to_score import part_to_score
    tree = ET.parse(orig)
    if mode:  # multipart run: same key repair and part choice as ops/convert_multipart
        from convert_multipart import fix_keys
        fix_keys(tree.getroot())
    mxl = MxlFile(tree)
    if mode in ("single", "all_parts"):
        parts = tree.getroot().findall("part")
        if mode == "single" and len(parts) != 1:
            raise Exception(f"mode single but {len(parts)} parts")
    elif mode == "piano":
        parts = [mxl.get_piano_part()]
    else:
        try:
            parts = [mxl.get_piano_part()]
        except AttributeError:  # same rule as ops/convert_sources
            parts = tree.getroot().findall("part")
            if len(parts) != 1:
                raise Exception(f"{len(parts)} parts, none identified as piano")
    tokens = Path(lmx).read_text().split()
    sizes = json.loads(part_tokens) if part_tokens else [len(tokens)]
    if len(sizes) != len(parts) or sum(sizes) != len(tokens):
        raise Exception(f"{len(parts)} parts / {sum(sizes)} tokens expected, lmx file has {len(tokens)} tokens")
    refs, backs, start = [], [], 0
    for part, n in zip(parts, sizes):
        refs.append(part_to_score(part))
        dele = Delinearizer(errout=sys.stderr)
        dele.process_text(" ".join(tokens[start:start + n]))
        backs.append(part_to_score(dele.part_element))
        start += n
    for path, scores in ((ref, refs), (back, backs)):
        sc, groups = combine(scores)
        sc.write(path, encoding="utf-8", xml_declaration=True)
        Path(str(path) + ".groups").write_text(json.dumps(groups))


def back_lmx(xml, lmx, work, mode="", part_tokens=None):
    back, ref = work / "back.musicxml", work / "ref.musicxml"
    cmd = [LMX_PYTHON, str(Path(__file__).resolve()), "--lmx-back", str(xml), str(lmx), str(back), str(ref)]
    if mode:
        cmd += [mode, json.dumps(part_tokens)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=TIMEOUT)
    if r.returncode != 0 or not back.exists() or not ref.exists():
        errs = [l for l in r.stderr.splitlines() if l.strip()]
        return None, None, "lmx back: " + (errs[-1][:70] if errs else f"exit {r.returncode}")
    return back, ref, None


def ekern_any_to_musicxml(text, out_path):
    """Like train.kern_target.ekern_to_musicxml but for any number of spines: all of them become staves of ONE part (left spine = lowest
    staff), as that function does for two. -> converter used or failure reason."""
    from train import kern_target as kt
    from eval.convert_kern import convert
    import music21
    lines = text.replace("·", "").replace("**ekern_1.0", "**kern").split("\n")
    n = lines[0].count("\t") + 1
    lines[1:1] = ["\t".join(["*part1"] * n), "\t".join(f"*staff{n - i}" for i in range(n))]
    out = Path(out_path)
    try:
        how = convert("\n".join(lines), str(kt.HUM2XML), out)
    except music21.exceptions21.Music21Exception as e:
        out.unlink(missing_ok=True)
        return f"unconvertible: {type(e).__name__}: {str(e)[:120]}"
    if how == "hum2xml" and kt.MERGE_PARTS and n == 2:  # merge_parts is written for exactly two; stats() merges by measure anyway
        out.write_text(kt.merge_parts(out.read_text()))
    return how


def back_kern(xml, ekern, work, any_spines=False):
    from train import kern_target as kt
    back = work / "back.musicxml"
    how = (ekern_any_to_musicxml if any_spines else kt.ekern_to_musicxml)(Path(ekern).read_text(), back)
    if not back.exists():
        return None, None, "kern back: " + how[:60]
    return back, Path(xml), None


def musicdiff_one(ref, back, work):
    """-> (ed, numsyms) or raises. One pair per musicdiff call so that a crash or timeout only costs that file."""
    from eval.harness import _parse_csv
    for sub in ("gt", "pred", "out"):
        (work / sub).mkdir(exist_ok=True)
    (work / "gt" / "0.musicxml").write_bytes(Path(ref).read_bytes())
    (work / "pred" / "0.musicxml").write_bytes(Path(back).read_bytes())
    subprocess.run([sys.executable, "-m", "musicdiff", "--ml_training_evaluation", "--ground_truth_folder", "gt",
                    "--predicted_folder", "pred", "--output_folder", "out"], cwd=work, capture_output=True, check=True, timeout=TIMEOUT)
    scored = _parse_csv(work / "out" / "output.csv")
    if not scored:
        raise ValueError("musicdiff dropped the pair")
    p = next(iter(scored.values()))
    return p["ed"], p["numsyms"]


class StepTimeout(Exception):
    pass


def with_alarm(fn, *a):  # in-process steps (music21 fallbacks) get the same 60 s as the subprocesses
    def fire(*_):
        raise StepTimeout(f"> {TIMEOUT}s")
    signal.signal(signal.SIGALRM, fire)
    signal.alarm(TIMEOUT)
    try:
        return fn(*a)
    finally:
        signal.alarm(0)


def check_one(job):
    """job: (fmt, xml, out_file[, {"mode", "part_tokens"}]) -> dict(fmt, ok_convert, back_ok, reason, compare.., ed, numsyms, ned_reason). Never raises."""
    fmt, xml, out_file, *extra = job
    res = {"fmt": fmt, "ok_convert": False, "back_ok": False, "reason": None}
    if not Path(out_file).is_file() or Path(out_file).stat().st_size == 0:
        return {**res, "reason": "format output missing or empty"}
    res["ok_convert"] = True
    with tempfile.TemporaryDirectory() as d:
        work = Path(d)
        try:
            kw = extra[0] if extra else {}
            back, ref, why = with_alarm(lambda: (back_lmx if fmt == "lmx" else back_kern)(xml, out_file, work, **kw))
            if why:
                return {**res, "reason": why}
            sides = []
            for f in (ref, back):
                parts = ET.parse(f).getroot().findall("part")
                g = Path(str(f) + ".groups")
                sides.append(stats_groups(parts, json.loads(g.read_text()) if g.exists() else [len(parts)]))
            res.update(compare_groups(*sides), back_ok=True)
        except subprocess.TimeoutExpired:
            return {**res, "reason": f"{fmt} back: timeout"}
        except StepTimeout:
            return {**res, "reason": f"{fmt} back: timeout"}
        except Exception as e:
            return {**res, "reason": f"{fmt} back: crash " + reason_of(e)}
        try:
            res["ed"], res["numsyms"] = with_alarm(musicdiff_one, ref, back, work)
        except (subprocess.TimeoutExpired, StepTimeout):
            res["ned_reason"] = "ned: timeout"
        except Exception as e:
            res["ned_reason"] = "ned: " + reason_of(e)
    return res


def sample(rows, fmt, n):
    ok = [r for r in rows if r.get(f"{fmt}_ok")]
    return sorted(ok, key=lambda r: hashlib.sha256(r["input"].encode()).hexdigest())[:n], len(ok)


def job_of(out, suffix, fmt, r):
    key = r["input"].replace("/", "__") if r["route"] == "raw" else r["input"][:-len(".musicxml")]
    ext = "ekern" if fmt == "kern" else "lmx"
    job = (fmt, str(out / "xml" / (key + ".musicxml")), str(out / f"{fmt}{suffix}" / f"{key}.{ext}"))
    if suffix and fmt == "kern":
        job += ({"any_spines": True},)
    if suffix and fmt == "lmx":
        job += ({"mode": r["lmx_mode"], "part_tokens": r["lmx_part_tokens"]},)
    return job


def summarise(fmt, n_pool_ok, results):
    done = [r for r in results if r["back_ok"]]
    fails = Counter(r["reason"] for r in results if r["reason"])
    fails.update(r["ned_reason"] for r in done if r.get("ned_reason"))
    scored = [r for r in done if "ed" in r]
    pitches = sum(r["pitches"] for r in done)

    def rate(k, den):
        return sum(r[k] for r in done) / den if den else None
    ed, syms = sum(r["ed"] for r in scored), sum(r["numsyms"] for r in scored)
    return {"n_sampled": len(results), "n_ok_convert": sum(r["ok_convert"] for r in results), "n_back_ok": len(done),
            "notes_match_rate": rate("notes_equal", len(done)), "rests_match_rate": rate("rests_equal", len(done)),
            "notes_and_rests_match_rate": sum(r["notes_equal"] and r["rests_equal"] for r in done) / len(done) if done else None, "measures_match_rate": rate("measures_equal", len(done)),
            "pitch_match_rate": rate("pitches_found", pitches), "ned_pooled": ed / syms if syms else None,
            "denominators": {"notes_match_rate": len(done), "rests_match_rate": len(done), "notes_and_rests_match_rate": len(done), "measures_match_rate": len(done), "pitch_match_rate": pitches,
                             "ned_pooled": syms, "ned_files_scored": len(scored)},
            "n_rows_ok_in_results": n_pool_ok, "failures": dict(fails)}


def main():
    if "--lmx-back" in sys.argv:
        return lmx_back(*sys.argv[2:8])
    ap = argparse.ArgumentParser()
    ap.add_argument("sid")
    ap.add_argument("--suffix", default="")
    ap.add_argument("--workers", type=int, default=2)
    ap.add_argument("--n", type=int, default=50)
    a = ap.parse_args()
    s = "_" + a.suffix if a.suffix else ""
    out = ROOT / "data/converted" / a.sid
    results_path = out / f"results{s}.jsonl"
    if not results_path.exists():
        print(f"{results_path} does not exist (yet): nothing checked", file=sys.stderr)
        sys.exit(2)
    rows = [json.loads(l) for l in results_path.read_text().splitlines() if l.strip()]
    report, picked = {}, {}
    for fmt in ("kern", "lmx"):
        picked[fmt], n_ok = sample(rows, fmt, a.n)
        picked[fmt] = ([job_of(out, s, fmt, r) for r in picked[fmt]], n_ok)
    jobs = [j for fmt in picked for j in picked[fmt][0]]
    with Pool(a.workers) as pool:
        res = pool.map(check_one, jobs, chunksize=1)
    for fmt in picked:
        report[fmt] = summarise(fmt, picked[fmt][1], [r for r in res if r["fmt"] == fmt])
    dst = out / f"roundtrip{s}.json"
    tmp = dst.with_name(dst.name + ".tmp")
    tmp.write_text(json.dumps(report, indent=1))
    tmp.replace(dst)
    print(a.sid, json.dumps({f: {k: v for k, v in r.items() if k != "denominators"} for f, r in report.items()}))


if __name__ == "__main__":
    main()
