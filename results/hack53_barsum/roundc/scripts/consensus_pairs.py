"""Arm 4 input: per line, the pinned-scorer edit distance between the samebars-reranked outputs of the three round C starts.
Directed: ed(pred=start i, truth=start j) for all i != j. A start whose selected hypothesis did not convert gets distance None.
Usage: consensus_pairs.py <out.jsonl> <workers> <start_dir>:<scored.jsonl>:<xml_dir> x3  (order = start index)"""
import json, sys, signal
from multiprocessing import Pool
sys.path.insert(0, __file__.rsplit("/", 1)[0])
from sel_common import load_scored, selections
import music21 as m21, converter21
from musicdiff import DetailLevel
from musicdiff.annotation import AnnScore
from musicdiff.comparison import Comparison
converter21.register()

out, nw = sys.argv[1], int(sys.argv[2])
starts = [a.split(":") for a in sys.argv[3:]]
SEL = []
for name, scored, xdir in starts:
    by, _ = load_scored(scored)
    SEL.append((name, xdir, selections(by)["samebars"]))


def ann(path, as_truth):
    try:
        s = m21.converter.parse(path, forceSource=True, acceptSyntaxErrors=not as_truth)
        if isinstance(s, m21.stream.Opus): s = s.scores[0]
    except Exception:
        if as_truth:
            raise
        s = m21.stream.Score()
    return AnnScore(s, DetailLevel.Default)


def one(pid):
    signal.alarm(900)
    paths, ok = [], []
    for name, xdir, sel in SEL:
        h = sel[pid]
        paths.append(f"{xdir}/{pid}/{h['k']}.musicxml"); ok.append(bool(h["ok"]))
    d = {}
    for i in range(3):
        for j in range(3):
            if i == j: continue
            if not (ok[i] and ok[j]):
                d[f"{i}{j}"] = None; continue
            try:
                ap, ag = ann(paths[i], False), ann(paths[j], True)
                _, ed = Comparison.annotated_scores_diff(ap, ag)
                d[f"{i}{j}"] = ed
            except Exception as e:
                d[f"{i}{j}"] = None
    return {"page_id": pid, "ok": ok, "k": [SEL[s][2][pid]["k"] for s in range(3)], "ed": d}


if __name__ == "__main__":
    pids = sorted(set.intersection(*[set(s[2]) for s in SEL]))
    with Pool(nw) as p, open(out, "w") as f:
        for r in p.imap_unordered(one, pids, chunksize=2):
            f.write(json.dumps(r) + "\n")
    print("lines", len(pids))
