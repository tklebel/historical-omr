"""Round 2 (1): size of the exact-copy gap. The unchanged eval answer of EVERY OLiMPiC-scanned eval page (2,472: tuning 1,396, confirm 1,076) is converted with the builder's label_system
and written as a line of the scratch set data/datasets/arrangement-leak-probe-controls (6 workers); the chain is then run on it by assemble_and_chain.sh-style steps (run_chain_set.sh)."""
import json, sys, tempfile
from multiprocessing import Pool
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
OUT = Path(__file__).resolve().parent / "out"
for p in (ROOT, ROOT / "ops", ROOT / "train"): sys.path.insert(0, str(p))
import render_lines as RL
SET = ROOT / "data/datasets/arrangement-leak-probe-controls"


def one(r):
    work = Path(tempfile.mkdtemp(prefix="ctl-", dir=str(OUT)))
    ek, _, why = RL.label_system(Path(r["gt"]).read_bytes(), False, work)
    import shutil; shutil.rmtree(work)
    return {"id": f"planted/ident/{r['page_id']}", "page": r["page_id"], "tier": r["tier"], "score": r["page_id"], "ekern": ek, "why": why}


if __name__ == "__main__":
    pages = [json.loads(l) for l in open(ROOT / "data/eval/olimpic-scanned/manifest.jsonl")]
    with Pool(6) as p:
        res = p.map(one, pages, chunksize=20)
    SET.mkdir(exist_ok=True)
    ok = [r for r in res if r["ekern"]]
    with open(SET / "train.jsonl", "w") as f:
        for r in ok: f.write(json.dumps({k: r[k] for k in ("id", "page", "tier", "score", "ekern")}, ensure_ascii=False) + "\n")
    print(len(pages), "pages;", len(ok), "converted;", len(res) - len(ok), "failed:", sorted({r["why"] for r in res if not r["ekern"]})[:3])
