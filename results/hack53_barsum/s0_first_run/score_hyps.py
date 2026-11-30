"""Convert every hypothesis (LMX) to MusicXML with the project's converter, score it against the truth with the pinned musicdiff
(same calls as the harness), and measure its bar lengths.
Usage: score_hyps.py <nbest.jsonl or greedy.jsonl> <out.jsonl> <xml_dir> [workers]
Input rows: {"page_id", "hyps": [{"lmx", "logp", ...}]}  or greedy rows {"page_id", "lmx"} (treated as one hypothesis).
Output rows: {"page_id", "k", "logp", "ok", "ed", "ng", "np", "bars": [[staff lengths...], ...], "ts": [bar length from a time signature or null, ...]}
A hypothesis that fails conversion scores like the harness placeholder: ed = ng, np = 0 (NED 1 for that line)."""
import json, os, sys, signal
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, "/data/nfs/tims/historical-omr-errors/repo")
os.environ.setdefault("LMX_PYTHON", "/data/nfs/tims/historical-omr-errors/lmx313/bin/python")
from train.lmx_target import lmx_to_musicxml
import music21 as m21, converter21
from musicdiff import DetailLevel
from musicdiff.annotation import AnnScore
from musicdiff.comparison import Comparison
converter21.register()
MAN = {json.loads(l)["page_id"]: json.loads(l) for l in open("/data/nfs/datasets/historical-omr/eval/olimpic-scanned/manifest.jsonl")}
_GT = {}


def gt_ann(pid):
    if pid not in _GT:
        g = m21.converter.parse(MAN[pid]["gt"], forceSource=True, acceptSyntaxErrors=False)
        if isinstance(g, m21.stream.Opus): g = g.scores[0]
        _GT[pid] = AnnScore(g, DetailLevel.Default)
    return _GT[pid]


def bar_lengths(s):
    """Per bar: list of staff lengths (quarter notes, highest end time of anything in the staff); and the bar length of the time
    signature in force (None before any time signature in this line)."""
    parts = list(s.parts)
    meas = [list(p.getElementsByClass(m21.stream.Measure)) for p in parts]
    n = min(len(m) for m in meas) if meas else 0
    bars, ts, cur = [], [], None
    for i in range(n):
        for m in (meas[0][i],):
            t = m.getElementsByClass(m21.meter.TimeSignature)
            if t: cur = float(t[0].barDuration.quarterLength)
        bars.append([round(float(ms[i].highestTime), 4) for ms in meas])
        ts.append(cur)
    return bars, ts


def one(job):
    pid, k, lmx, logp, xml = job
    signal.alarm(900)
    try:
        ok = lmx_to_musicxml(lmx, xml) == "ok"
        ag = gt_ann(pid); ng = ag.notation_size()
        if not ok:
            return {"page_id": pid, "k": k, "logp": logp, "ok": False, "ed": ng, "ng": ng, "np": 0, "bars": [], "ts": []}
        try:
            ps = m21.converter.parse(xml, forceSource=True, acceptSyntaxErrors=True)
            if isinstance(ps, m21.stream.Opus): ps = ps.scores[0]
        except Exception:
            ps = m21.stream.Score()
        ap = AnnScore(ps, DetailLevel.Default)
        _, ed = Comparison.annotated_scores_diff(ap, ag)
        try:
            bars, ts = bar_lengths(ps)
        except Exception:
            bars, ts = [], []
        return {"page_id": pid, "k": k, "logp": logp, "ok": True, "ed": ed, "ng": ng, "np": ap.notation_size(), "bars": bars, "ts": ts}
    except Exception as e:
        return {"page_id": pid, "k": k, "logp": logp, "error": repr(e)[:200]}


if __name__ == "__main__":
    src, out, xdir = sys.argv[1], sys.argv[2], Path(sys.argv[3])
    nw = int(sys.argv[4]) if len(sys.argv) > 4 else 96
    jobs = []
    for l in open(src):
        r = json.loads(l)
        hyps = r["hyps"] if "hyps" in r else [{"lmx": r["lmx"], "logp": None}]
        (xdir / r["page_id"]).mkdir(parents=True, exist_ok=True)
        for k, h in enumerate(hyps):
            jobs.append((r["page_id"], k, h["lmx"], h["logp"], str(xdir / r["page_id"] / f"{k}.musicxml")))
    jobs.sort(key=lambda j: j[0])   # lines together, so the truth is parsed once per worker as far as possible
    with Pool(nw) as p, open(out, "w") as f:
        for i, res in enumerate(p.imap_unordered(one, jobs, chunksize=4)):
            f.write(json.dumps(res) + "\n")
            if i % 500 == 0: print(i, len(jobs), flush=True)
