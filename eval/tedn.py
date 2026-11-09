"""TEDn (tree edit distance on notes) as used by Mayer et al. (arXiv 2403.13763, Zeus/OLiMPiC).

Not defined in the paper itself (Sec. 4 only says: Zhang-Shasha tree edit distance, notes flattened, own implementation,
original metric of Hajic jr. et al., ISMIR 2016). The definition here is the authors' code, imported unchanged:
  github.com/ufal/olimpic-icdar24 at commit f4f45ac523ebe09832342270a68b1b4368f63da2 (local clone data/raw/git/olimpic-icdar24)
  app/evaluation/TEDn.py (costs, note flattening), app/evaluation/TEDn_lmx_xml.py (LMX -> Delinearizer -> part, flavor),
  zeus/tedn_metric.py (pooling).
Definition: per line, TEDn = edit_cost(pred tree -> gold tree) / cost(build gold tree from a single root node), Zhang-Shasha (zss),
cost 1 per remove/insert of an element (insert of a <note> costs 1 + len(note code)), update = tag change + text Levenshtein.
Pooled value (zeus/tedn_metric.py): sum(edit costs) / sum(gold costs) over lines, printed there as a percentage.
flavor "full": whole gold MusicXML part. flavor "lmx": gold and prediction pruned to what LMX can express (no directions, barlines,
harmony). Table 3 of the paper is "TEDn full".
The prediction is the raw LMX string (as the model wrote it, invalid LMX allowed: the Delinearizer is tolerant; if it crashes the
prediction counts as an empty part, i.e. per-line TEDn 1 or more). A missing prediction is an empty string, same.
Our gold is MusicXML from the manifest, the same one-part format as OLiMPiC gold.

CLI: python eval/tedn.py DECODE_DIR [--eval-set olimpic-scanned --tier tuning --flavor full --workers 8]
  DECODE_DIR holds pred/<set>.<tier>.jsonl ({"page_id", "lmx"}) and score.<set>.<tier>.json (our OMR-NED per page).
Run heavy sets under: systemd-run --user --scope -p MemoryMax=32G .venv/bin/python eval/tedn.py ...
"""
import argparse
import json
import multiprocessing
import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
OLIMPIC = PROJECT / "data/raw/git/olimpic-icdar24"
OLIMPIC_COMMIT = "f4f45ac523ebe09832342270a68b1b4368f63da2"
sys.path.insert(0, str(OLIMPIC))
from app.evaluation.TEDn_lmx_xml import TEDn_lmx_xml  # noqa: E402  (their code, unchanged)


def tedn_line(pred_lmx: str | None, gold_musicxml: str, flavor: str = "full") -> tuple[int, int]:
    """(edit_cost, gold_cost) for one line; TEDn of the line = edit / gold."""
    r = TEDn_lmx_xml(pred_lmx or "", gold_musicxml, flavor=flavor)
    return r.edit_cost, r.gold_cost


def _job(args):
    page_id, pred, gold_path, flavor = args
    edit, gold = tedn_line(pred, Path(gold_path).read_text(encoding="utf-8"), flavor)
    return page_id, edit, gold


def tedn_set(preds: dict, gold_paths: dict, flavor: str = "full", workers: int = 8) -> dict:
    """preds: page_id -> lmx string or None; gold_paths: page_id -> musicxml path (the manifest; its pages are the denominator).
    Returns {"pages": {id: {edit, gold, tedn}}, "pooled": sum edit / sum gold, "n": n}."""
    jobs = [(p, preds.get(p), g, flavor) for p, g in gold_paths.items()]
    with multiprocessing.Pool(workers) as pool:
        rows = pool.map(_job, jobs, chunksize=4)
    pages = {p: {"edit": e, "gold": g, "tedn": e / g} for p, e, g in rows}
    return {"pages": pages, "n": len(pages),
            "pooled": sum(v["edit"] for v in pages.values()) / sum(v["gold"] for v in pages.values()),
            "mean_per_line": sum(v["tedn"] for v in pages.values()) / len(pages)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("decode_dir")
    ap.add_argument("--eval-set", default="olimpic-scanned")
    ap.add_argument("--tier", default="tuning")
    ap.add_argument("--flavor", default="full", choices=["full", "lmx"])
    ap.add_argument("--workers", type=int, default=8)
    ap.add_argument("--out", help="write per-line json here")
    a = ap.parse_args()
    d = Path(a.decode_dir)
    manifest = [json.loads(l) for l in open(PROJECT / "data/eval" / a.eval_set / "manifest.jsonl") if l.strip()]
    rows = [r for r in manifest if r["tier"] == a.tier]
    gold = {r["page_id"]: r["gt"] for r in rows}
    preds = {}
    for l in open(d / "pred" / f"{a.eval_set}.{a.tier}.jsonl"):
        if l.strip():
            j = json.loads(l)
            preds[j["page_id"]] = j.get("lmx")
    res = tedn_set(preds, gold, a.flavor, a.workers)
    if a.out:
        Path(a.out).write_text(json.dumps(res))
    print(f"TEDn-{a.flavor} pooled (sum edit / sum gold): {100 * res['pooled']:.3f}%  mean per line: {100 * res['mean_per_line']:.3f}%  n_lines={res['n']}  "
          f"missing_pred={sum(1 for p in gold if not preds.get(p))}")
    sf = d / f"score.{a.eval_set}.{a.tier}.json"
    if not sf.exists():
        return
    s = json.load(open(sf))
    rf = PROJECT / "data/eval/results" / s["model"] / f"{a.eval_set}.{a.tier}{'.s%d' % s['seed'] if s.get('seed') else ''}.json"
    r = json.load(open(rf))  # per-page OMR-NED lives in the harness result file, not in the decode dir
    ned = {p["page_id"]: p["ed"] / p["gt_numsyms"] for p in r["pages"]}
    import statistics
    both = [p for p in res["pages"] if p in ned]
    xs = [res["pages"][p]["tedn"] for p in both]
    ys = [ned[p] for p in both]
    print(f"OMR-NED pooled (harness result {rf.name}): {r['omr_ned']:.4f} n_pages={r['n_pages']}; per-line OMR-NED mean {statistics.mean(ys):.4f} (n={len(ys)}); "
          f"per-line TEDn mean {statistics.mean(xs):.4f}; Pearson r={statistics.correlation(xs, ys):.3f}")




if __name__ == "__main__":
    main()
