"""FROZEN. Truth-free per-hypothesis statistics: LMX -> MusicXML (project converter), notation size of the prediction (AnnScore of the
prediction alone), bar table. Same logic as shared/scripts/score_hyps.py (hypotheses) and scripts/score_xml.py / e12_score.py
(given MusicXML) with every truth-dependent quantity removed. Runs in the scorer venv.
Usage: hypstats.py lmx <nbest.jsonl> <xml_dir> <out.jsonl> <workers>     (hyps converted to xml_dir/<pid>/<k>.musicxml)
       hypstats.py xml <jobs.jsonl rows {id, page_id, xml}> <out.jsonl> <workers>"""
import json, os, sys, signal, warnings
warnings.filterwarnings("ignore")
from multiprocessing import Pool
from pathlib import Path
sys.path.insert(0, "/data/nfs/tims/historical-omr-errors/repo")
os.environ.setdefault("LMX_PYTHON", "/data/nfs/tims/historical-omr-errors/lmx313/bin/python")
from train.lmx_target import lmx_to_musicxml
import music21 as m21, converter21
from musicdiff import DetailLevel
from musicdiff.annotation import AnnScore
converter21.register()


def bar_lengths(s):   # verbatim from shared/scripts/score_hyps.py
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


def stats_of(xml):
    try:
        ps = m21.converter.parse(xml, forceSource=True, acceptSyntaxErrors=True)
        if isinstance(ps, m21.stream.Opus): ps = ps.scores[0]
        parsed = True
    except Exception:
        ps = m21.stream.Score(); parsed = False
    ap = AnnScore(ps, DetailLevel.Default)
    try:
        bars, ts = bar_lengths(ps)
    except Exception:
        bars, ts = [], []
    return parsed, ap.notation_size(), bars, ts


def one_lmx(job):
    pid, k, lmx, logp, xml = job
    signal.alarm(900)
    try:
        ok = lmx_to_musicxml(lmx, xml) == "ok"
        if not ok:
            return {"page_id": pid, "k": k, "logp": logp, "ok": False, "np": 0, "bars": [], "ts": []}
        _, n, bars, ts = stats_of(xml)
        return {"page_id": pid, "k": k, "logp": logp, "ok": True, "np": n, "bars": bars, "ts": ts}
    except Exception as e:
        return {"page_id": pid, "k": k, "logp": logp, "error": repr(e)[:200]}


def one_xml(j):
    signal.alarm(900)
    try:
        if not j.get("xml") or not os.path.exists(j["xml"]):
            return {**j, "ok": False, "np": 0, "bars": [], "ts": []}
        parsed, n, bars, ts = stats_of(j["xml"])
        return {**j, "ok": parsed, "np": n, "bars": bars, "ts": ts}
    except Exception as e:
        return {**j, "error": repr(e)[:200]}


if __name__ == "__main__":
    mode = sys.argv[1]
    Path(sys.argv[4] if mode == "lmx" else sys.argv[3]).parent.mkdir(parents=True, exist_ok=True)
    if mode == "lmx":
        src, xdir, out, nw = sys.argv[2], Path(sys.argv[3]), sys.argv[4], int(sys.argv[5])
        jobs = []
        for l in open(src):
            r = json.loads(l); (xdir / r["page_id"]).mkdir(parents=True, exist_ok=True)
            for k, h in enumerate(r["hyps"]):
                jobs.append((r["page_id"], k, h["lmx"], h["logp"], str(xdir / r["page_id"] / f"{k}.musicxml")))
        fn = one_lmx
    else:
        jobs = [json.loads(l) for l in open(sys.argv[2])]; out, nw = sys.argv[3], int(sys.argv[4]); fn = one_xml
    with Pool(nw) as p, open(out, "w") as f:
        for r in p.imap_unordered(fn, jobs, chunksize=4):
            f.write(json.dumps(r) + "\n")
    print("DONE", len(jobs), flush=True)
