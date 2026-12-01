"""FROZEN pinned-scorer distances between predictions (no truth): per line, D[i][j] = ed(pred = candidate i, truth = candidate j) over
the pool candidates, and for the external systems De[e][i] = ed(pred = extra e, truth = cand i), Die[e][i] = ed(pred = cand i,
truth = extra e), Dxx between extras. Same parse/compare/reuse logic as scripts/pool_dist.py, pool_full.py and e12_dist.py
(checked identical to fresh parsing). Runs in the scorer venv.
Usage: distances.py <jobs.jsonl rows {page_id, xml: [...], ok: [...], xml_x: [...], ok_x: [...]}> <out.jsonl> <workers>"""
import json, sys, signal, warnings
warnings.filterwarnings("ignore")
from multiprocessing import Pool
import music21 as m21, converter21
from musicdiff import DetailLevel
from musicdiff.annotation import AnnScore
from musicdiff.comparison import Comparison
converter21.register()


def parse(path, as_truth):   # verbatim from scripts/pool_dist.py
    try:
        s = m21.converter.parse(path, forceSource=True, acceptSyntaxErrors=not as_truth)
        if isinstance(s, m21.stream.Opus): s = s.scores[0]
    except Exception:
        if as_truth:
            return None
        s = m21.stream.Score()
    return AnnScore(s, DetailLevel.Default)


def one(j):
    signal.alarm(7200)
    locs = list(zip(j["xml"], j["ok"])) + list(zip(j["xml_x"], j["ok_x"]))
    n0, nx = len(j["xml"]), len(j["xml_x"])
    empty = lambda: AnnScore(m21.stream.Score(), DetailLevel.Default)
    pred = [parse(p, False) if ok else empty() for p, ok in locs]
    truth = [parse(p, True) if ok else None for p, ok in locs]

    def d(i, k):
        if truth[k] is None: return None
        try: return Comparison.annotated_scores_diff(pred[i], truth[k])[1]
        except Exception: return None
    D = [[0 if i == k else d(i, k) for k in range(n0)] for i in range(n0)]
    return {"page_id": j["page_id"], "D": D, "De": [[d(n0 + e, i) for i in range(n0)] for e in range(nx)],
            "Die": [[d(i, n0 + e) for i in range(n0)] for e in range(nx)],
            "Dxx": [[0 if a == b else d(n0 + a, n0 + b) for b in range(nx)] for a in range(nx)]}


if __name__ == "__main__":
    import os; os.makedirs(os.path.dirname(os.path.abspath(sys.argv[2])), exist_ok=True)
    jobs = [json.loads(l) for l in open(sys.argv[1])]
    jobs.sort(key=lambda j: -len(j["xml"]))
    with Pool(int(sys.argv[3])) as p, open(sys.argv[2], "w") as f:
        for r in p.imap_unordered(one, jobs, chunksize=1):
            f.write(json.dumps(r) + "\n")
    print("DONE", len(jobs), flush=True)
