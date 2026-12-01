"""CPU step: pick one hypothesis per line from the n-best file and write a run dir the frozen scorer reads.
usage: python ops/beam_rerank.py <run_dir> <eval_set> <tier> <variant> [beam=8]
variants: top1 (best beam score), barsum (the shared rule of train/barsum.py, from Tim's #53: highest share of valid bars among hypotheses with the bar count of the top-1, ties by log-prob),
          barsum_nobars (same without the bar-count restriction), alina (fewest bar_sum violations among same-bar-count hyps, ties logp; with the shared rule this equals barsum),
          alinakey (fewest bar_sum + key_natural + key_redundant violations, same restriction)
writes train/runs/decode.beam8[rerank|rerankkey].<base>/ with manifest.json (copy), pred/<eval_set>.<tier>.jsonl and decode.log (EXIT_CODE 0, from the n-best decode log)."""
import json, os, shutil, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "ops")); sys.path.insert(0, str(ROOT / "train"))
import barsum
import lmx_rewards as L

def tim_share(hyps, ms_list):
    """Share of ok bars per hypothesis (the rule of Tim's #53, now the one shared rule of train/barsum.py)."""
    return barsum.share_ok(ms_list)

def pick(h, variant):
    toks = [L.strip_directions(x["lmx"].split()) for x in h]   # LMX-plus: direction marks (and the staff token after each) out before the bar rules
    nm = [len(L.parse(t)) for t in toks]
    same = [i for i in range(len(h)) if nm[i] == nm[0]]
    if variant == "top1": return 0
    if variant == "barsum":
        sh = tim_share(h, [L.parse(t) for t in toks]); cand = same
        return max(cand, key=lambda i: (sh[i], h[i]["logp"]))
    if variant == "barsum_nobars":
        sh = tim_share(h, [L.parse(t) for t in toks])
        return max(range(len(h)), key=lambda i: (sh[i], h[i]["logp"]))
    chk = [L.check(t) for t in toks]
    viol = (lambda c: len(c["bar_sum"])) if variant == "alina" else (lambda c: len(c["bar_sum"]) + len(c["key_natural"]) + len(c["key_redundant"]))
    return min(same, key=lambda i: (viol(chk[i]), -h[i]["logp"]))

if __name__ == "__main__":
    run, eval_set, tier, variant = Path(sys.argv[1]), sys.argv[2], sys.argv[3], sys.argv[4]
    beam = int(sys.argv[5]) if len(sys.argv) > 5 else 8
    name = {"top1": "decode.beam%d", "barsum": "decode.beam%drerank", "barsum_nobars": "decode.beam%drerankfree", "alina": "decode.beam%drerankalina", "alinakey": "decode.beam%drerankkey"}[variant] % beam
    dst = ROOT / "train" / "runs" / (os.environ["OUT_NAME"] if os.environ.get("OUT_NAME") else f"{name}.{run.name}")
    (dst / "pred").mkdir(parents=True, exist_ok=True)
    shutil.copy(run / "manifest.json", dst / "manifest.json")
    rows = [json.loads(l) for l in (run / "pred" / f"{eval_set}.{tier}.nbest{beam}.jsonl").read_text().splitlines()]
    n_man = sum(1 for l in (ROOT / 'data' / 'eval' / eval_set / 'manifest.jsonl').read_text().splitlines() if json.loads(l)['tier'] == tier)
    assert len(rows) == n_man, f'n-best file has {len(rows)} lines, manifest tier has {n_man}: decode did not finish'
    changed = 0
    with open(dst / "pred" / f"{eval_set}.{tier}.jsonl", "w") as f:
        for r in rows:
            i = pick(r["hyps"], variant); changed += i != 0
            h = r["hyps"][i]
            f.write(json.dumps({"page_id": r["page_id"], "lmx": h["lmx"], "n_tokens": len(h["lmx"].split()), "hit_max_len": not h["fin"], "pick": i}) + "\n")
    # EXIT_CODE line: the n-best decode of this run finished (its own log has the same line) with every page present
    (dst / "decode.log").write_text(f"derived from {run.name} nbest{beam} {eval_set}.{tier}, variant {variant}, {len(rows)} lines, {changed} changed from top-1\nEXIT_CODE 0\n")
    print(f"{dst.name}: {len(rows)} lines, {changed} changed from top-1")
