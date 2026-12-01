"""FROZEN copy of scripts/score_xml.py with the manifest as an argument (truth read only in this optional stage).
Usage: score_truth.py <manifest.jsonl> <jobs.jsonl rows {page_id, xml, id}> <out.jsonl> <workers>"""
import json, os, sys, signal, warnings
warnings.filterwarnings("ignore")
from multiprocessing import Pool
import music21 as m21, converter21
from musicdiff import DetailLevel
from musicdiff.annotation import AnnScore
from musicdiff.comparison import Comparison
converter21.register()
MAN = {r["page_id"]: r for r in map(json.loads, open(sys.argv[1]))}


def bar_lengths(s):
    parts = list(s.parts); meas = [list(p.getElementsByClass(m21.stream.Measure)) for p in parts]
    n = min(len(m) for m in meas) if meas else 0; bars, ts, cur = [], [], None
    for i in range(n):
        t = meas[0][i].getElementsByClass(m21.meter.TimeSignature)
        if t: cur = float(t[0].barDuration.quarterLength)
        bars.append([round(float(ms[i].highestTime), 4) for ms in meas]); ts.append(cur)
    return bars, ts


_GT = {}
def one(j):
    pid, xml = j["page_id"], j["xml"]; signal.alarm(900)
    try:
        if pid not in _GT:
            if len(_GT) > 32: _GT.clear()
            g = m21.converter.parse(MAN[pid]["gt"], forceSource=True, acceptSyntaxErrors=False)
            if isinstance(g, m21.stream.Opus): g = g.scores[0]
            _GT[pid] = AnnScore(g, DetailLevel.Default)
        ag = _GT[pid]; ng = ag.notation_size()
        try:
            ps = m21.converter.parse(xml, forceSource=True, acceptSyntaxErrors=True)
            if isinstance(ps, m21.stream.Opus): ps = ps.scores[0]
        except Exception:
            ps = m21.stream.Score()
        ap = AnnScore(ps, DetailLevel.Default); _, ed = Comparison.annotated_scores_diff(ap, ag)
        try: bars, ts = bar_lengths(ps)
        except Exception: bars, ts = [], []
        return {**j, "ed": ed, "ng": ng, "np": ap.notation_size(), "bars": bars, "ts": ts}
    except Exception as e:
        return {**j, "error": repr(e)[:200]}


if __name__ == "__main__":
    os.makedirs(os.path.dirname(os.path.abspath(sys.argv[3])), exist_ok=True)
    jobs = sorted((json.loads(l) for l in open(sys.argv[2])), key=lambda j: j["page_id"])
    with Pool(int(sys.argv[4])) as p, open(sys.argv[3], "w") as f:
        for r in p.imap_unordered(one, jobs, chunksize=8): f.write(json.dumps(r) + "\n")
    print("DONE", len(jobs))
