"""Per-line consensus of the three hero starts (#53 rule, Tim's P2 stack): per line pick the start whose output is closest to the other two.
Distance = musicdiff edit count ed(pred=start i, truth=start j) over j != i, summed; a start that does not parse gets inf; ties go to the lowest start index.
usage: python ops/consensus3.py <vreset|plain> <set> <workers>
Inputs: train/runs/hero1.mix50.s<k>.avgB.beam8rerank/pred/<set>.tuning/*.musicxml, reset first if 'vreset' (lab/tims_overnight/voice_reset).
Outputs: scored folder data/eval/results/hero1.mix50.consensus3.avgB.beam8rerank[.vreset]/ (frozen harness), picks in the work dir."""
import json, sys, signal, shutil
from pathlib import Path
from multiprocessing import Pool
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT)); sys.path.insert(0, str(ROOT / "lab/tims_overnight/voice_reset"))
variant, eset, nw = sys.argv[1], sys.argv[2], int(sys.argv[3])
WORK = Path("/data/nfs/ruggsea/wt-consensus3") / variant / eset
SRC = [ROOT / f"train/runs/hero1.mix50.s{n}.avgB.beam8rerank/pred/{eset}.tuning" for n in range(3)]
INF = float("inf")

def reset_all():
    import voice_reset
    dirs = []
    for n, s in enumerate(SRC):
        d = WORK / f"s{n}"
        if not (d / "voice_reset.jsonl").exists():
            tmp = WORK / f"s{n}.tmp"; shutil.rmtree(tmp, ignore_errors=True); tmp.mkdir(parents=True)
            with Pool(nw) as p:
                p.map(voice_reset._one, [(f, tmp / f.name) for f in sorted(s.glob("*.musicxml"))], chunksize=8)
            (tmp / "voice_reset.jsonl").write_text("done\n"); tmp.rename(d)
        dirs.append(d)
    return dirs

def ann(path, as_truth):
    import music21 as m21
    from musicdiff import DetailLevel
    from musicdiff.annotation import AnnScore
    try:
        s = m21.converter.parse(str(path), forceSource=True, acceptSyntaxErrors=not as_truth)
        if isinstance(s, m21.stream.Opus): s = s.scores[0]
    except Exception:
        if as_truth: raise
        s = m21.stream.Score()
    return AnnScore(s, DetailLevel.Default)

def one(a):
    pid, paths = a
    from musicdiff.comparison import Comparison
    signal.alarm(900)
    d = {}
    for i in range(3):
        for j in range(3):
            if i == j: continue
            if not (paths[i].exists() and paths[j].exists()): d[f"{i}{j}"] = None; continue
            try:
                _, ed = Comparison.annotated_scores_diff(ann(paths[i], False), ann(paths[j], True)); d[f"{i}{j}"] = ed
            except Exception:
                d[f"{i}{j}"] = None
    return {"page_id": pid, "ed": d}

if __name__ == "__main__":
    import converter21; converter21.register()
    from eval import harness
    WORK.mkdir(parents=True, exist_ok=True)
    dirs = reset_all() if variant == "vreset" else SRC
    pids = [r["page_id"] for r in harness.load_manifest(eset, "tuning")]
    pairs_f = WORK / "pairs.jsonl"
    if not pairs_f.exists():
        with Pool(nw) as p:
            rows = p.map(one, [(pid, [d / f"{pid}.musicxml" for d in dirs]) for pid in pids], chunksize=2)
        pairs_f.write_text("".join(json.dumps(r) + "\n" for r in rows))
    P = {json.loads(l)["page_id"]: json.loads(l) for l in open(pairs_f)}
    out = WORK / "consensus"; shutil.rmtree(out, ignore_errors=True); out.mkdir()
    picks, preds = [], {}
    for pid in pids:
        e = P[pid]["ed"]
        tot = [INF if any(e[f"{i}{j}"] is None for j in range(3) if j != i) else sum(e[f"{i}{j}"] for j in range(3) if j != i) for i in range(3)]
        i = min(range(3), key=lambda k: (tot[k], k)); picks.append(i)
        f = dirs[i] / f"{pid}.musicxml"
        if f.exists(): shutil.copy(f, out / f.name); preds[pid] = out / f.name
        else: preds[pid] = None
    name = "hero1.mix50.consensus3.avgB.beam8rerank" + (".vreset" if variant == "vreset" else "")
    r = harness.score(name, eset, "tuning", preds)
    print(eset, {k: r[k] for k in ("n_pages", "n_replaced_by_placeholder", "omr_ned", "ci95")}, "picks", [picks.count(k) for k in range(3)])
