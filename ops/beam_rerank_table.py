"""Markdown table of the beam/rerank variants from the frozen scorer's result files (data/eval/results/<model>/<set>.tuning.json), split by lines with and
without tuplets in the true score (truth_flags of ops/error_anatomy.py), plus the song-bootstrap 95% interval (2,000 resamples, seed 0) of the paired gain
over greedy and over beam 8 top-1. Pooled = sum of edits / sum of symbols of both, as ops/error_anatomy.py; asserted equal to the result file's omr_ned.
usage: python ops/beam_rerank_table.py > table.md"""
import json, sys
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parent.parent
R = ROOT / "data/eval/results"
sys.path.insert(0, str(ROOT / "ops"))
from error_anatomy import truth_flags
BASES = {"round C s0": ("beat2.agerender.s0", "beat2.agerender/{set}.tuning.json"), "MuSViT s1": ("musvit40k.ft.s1", "musvit40k.ft/{set}.tuning.s1.json")}
VARIANTS = [("greedy", None), ("beam 8 top-1", "decode.beam8"), ("beam 8 + bar-sum (Tim rule)", "decode.beam8rerank"), ("beam 8 + bar-sum, no bar-count limit", "decode.beam8rerankfree"),
            ("beam 8 + bar-sum (Alina rule 1)", "decode.beam8rerankalina"), ("beam 8 + bar-sum + key (rules 1, 2a, 2b)", "decode.beam8rerankkey")]
SETS = ["olimpic-scanned", "smb-dev2", "olimpic-drawn"]
rng = np.random.default_rng(0)

def load(p):
    d = json.load(open(p)); pg = sorted(d["pages"], key=lambda x: x["page_id"])
    ed = np.array([x["ed"] for x in pg], float); n = np.array([x["numsyms"] for x in pg], float)
    assert abs(ed.sum() / n.sum() - d["omr_ned"]) < 1e-9, p
    return [x["page_id"] for x in pg], [x["song"] for x in pg], ed, n

def tuplet_mask(set_, ids):
    man = {x["page_id"]: x for x in map(json.loads, (ROOT / "data/eval" / set_ / "manifest.jsonl").read_text().splitlines())}
    return np.array([bool(truth_flags(man[i]["gt"])[0]) for i in ids])

def boot(ed_a, n_a, ed_b, n_b, songs):
    """pooled(a) - pooled(b) with song resampling; positive = b better."""
    us = sorted(set(songs)); ix = [np.where(np.array(songs) == s)[0] for s in us]
    pt = ed_a.sum() / n_a.sum() - ed_b.sum() / n_b.sum(); g = []
    for _ in range(2000):
        r = np.concatenate([ix[k] for k in rng.integers(0, len(us), len(us))])
        g.append(ed_a[r].sum() / n_a[r].sum() - ed_b[r].sum() / n_b[r].sum())
    return pt, np.percentile(g, 2.5), np.percentile(g, 97.5)

print("| model | variant | set | OMR-NED | n lines | tuplet lines (n) | no-tuplet lines (n) | gain vs greedy [95% CI] | gain vs beam top-1 [95% CI] |\n|---|---|---|---|---|---|---|---|---|")
for bname, (base, greedy_path) in BASES.items():
    for s in SETS:
        res = {}
        for vname, m in VARIANTS:
            p = R / greedy_path.format(set=s) if m is None else R / f"{m}.{base}" / f"{s}.tuning.json"
            if p.exists(): res[vname] = load(p)
        if len(res) < 2: continue
        ids, songs, *_ = res["greedy"]
        tm = tuplet_mask(s, ids)
        for vname, _ in VARIANTS:
            if vname not in res: continue
            i2, s2, ed, n = res[vname]; assert i2 == ids
            cell = lambda m: f"{ed[m].sum() / n[m].sum():.4f} ({int(m.sum())})"
            g = boot(res["greedy"][2], res["greedy"][3], ed, n, songs) if vname != "greedy" else None
            t = boot(res["beam 8 top-1"][2], res["beam 8 top-1"][3], ed, n, songs) if "beam 8 top-1" in res and vname not in ("greedy", "beam 8 top-1") else None
            f = lambda x: "" if x is None else f"{x[0]:+.4f} [{x[1]:+.4f}, {x[2]:+.4f}]"
            print(f"| {bname} | {vname} | {s} | {ed.sum() / n.sum():.4f} | {len(ids)} | {cell(tm)} | {cell(~tm)} | {f(g)} | {f(t)} |")
