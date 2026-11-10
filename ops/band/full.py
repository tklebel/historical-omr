# Full tuning-dev set: per line and model, symbol counts by class (pred) and musicdiff alignment ops split into missing (ins), extra (del), edit.
# Run from the repo root; inputs from tmp/band (lin_worker.py + oracle.py make tmp/band/lmx, lmx_xml). usage: full.py <label> <xml_dir|-> ; label in LABELS. Output tmp/band/full/<label>.jsonl (atomic, skipped if present).
import sys, json, os, re, collections
from pathlib import Path
from multiprocessing import Pool
sys.path.insert(0, "."); sys.path.insert(0, "ops/band")
import music21 as m21
from musicdiff import DetailLevel
from musicdiff.annotation import AnnScore
from musicdiff.comparison import Comparison
from eval import harness
from classes import count_ann
LABELS = {"GT": None, "oracle.lmx": "tmp/band/lmx_xml", "zeus.lenient": "data/runs/lenient/zeus/pred/olimpic-scanned.tuning"}
for s in (0, 1, 2):
    LABELS[f"smt.s{s}"] = f"data/runs/lenient/matched.s{s}/pred/olimpic-scanned.tuning"
    LABELS[f"vlm7b.s{s}"] = f"data/runs/lenient/vlm.s{s}/pred/olimpic-scanned.tuning"
RESULT = {"GT": None, "oracle.lmx": "oracle.lmx-roundtrip/olimpic-scanned.tuning.s0.json", "zeus.lenient": "zeus-olimpic-1.0.lenient/olimpic-scanned.tuning.json",
          **{f"smt.s{s}": f"smt.matched.lmx.256k/olimpic-scanned.tuning{'.s%d' % s if s else ''}.json" for s in (0, 1, 2)},
          **{f"vlm7b.s{s}": f"vlm.a3.lmx.lenient/olimpic-scanned.tuning{'.s%d' % s if s else ''}.json" for s in (0, 1, 2)}}
D = DetailLevel.Default
def ann(path, syntax):
    try:
        sc = m21.converter.parse(path, forceSource=True, acceptSyntaxErrors=syntax)
        if isinstance(sc, m21.stream.Opus): sc = sc.scores[0]
    except Exception:
        sc = m21.stream.Score()
    return AnnScore(sc, D)
def kind(name):
    return "missing" if re.search(r"(^ins|ins$)", name) else "extra" if re.search(r"(^del|del$)", name) else "edit"

def one(a):
    label, row = a; p = row["page_id"]
    gt = ann(row["gt"], False)
    if label == "GT":
        return {"page_id": p, "classes": dict(count_ann(gt))}
    f = Path(LABELS[label]) / f"{p}.musicxml"
    if not (f.exists() and f.stat().st_size):
        f = Path("tmp/band/placeholder.musicxml"); f.write_text(harness.PLACEHOLDER)
    pr = ann(f, True)
    ops, ed = Comparison.annotated_scores_diff(pr, gt)
    by = collections.Counter(); names = collections.Counter()
    for op in ops:
        n = op[0]
        if n.startswith("extra"):
            e = op[1] or op[2]
            if e is not None and e.kind: n = re.sub("extra", e.kind, n)
        by[kind(n)] += op[3]; names[(kind(n), n)] += op[3]
    return {"page_id": p, "ed": ed, "numsyms": pr.notation_size() + gt.notation_size(), "gt_numsyms": gt.notation_size(),
            "pred_syms": pr.notation_size(), "ops": dict(by), "opnames": {f"{k}|{n}": v for (k, n), v in names.items()}, "classes": dict(count_ann(pr))}

if __name__ == "__main__":
    label = sys.argv[1]; out = Path("tmp/band/full") / f"{label}.jsonl"; out.parent.mkdir(exist_ok=True)
    if out.exists(): sys.exit(f"{out} exists")
    rows = harness.load_manifest("olimpic-scanned", "tuning")
    with Pool(6) as pool:
        res = pool.map(one, [(label, r) for r in rows], chunksize=4)
    if RESULT[label]:
        ref = {x["page_id"]: x for x in json.load(open("data/eval/results/" + RESULT[label]))["pages"]}
        bad = [r["page_id"] for r in res if (r["ed"], r["numsyms"], r["gt_numsyms"]) != (ref[r["page_id"]]["ed"], ref[r["page_id"]]["numsyms"], ref[r["page_id"]]["gt_numsyms"])]
        print(label, "lines differing from the result JSON in (ed, numsyms, gt_numsyms):", len(bad), bad[:5])
        if bad: sys.exit(1)
    tmp = out.with_suffix(".tmp"); tmp.write_text("\n".join(json.dumps(r) for r in res)); os.replace(tmp, out); print(label, "written", len(res))
